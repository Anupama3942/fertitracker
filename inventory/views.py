from datetime import timedelta
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Sum
from accounts.decorators import role_required, require_asc_head, forbid_response
from accounts.permissions import can_write_off_stock
from django.utils.translation import gettext as _
from core.models import Warehouse, ASCCentre, FertilizerProduct
from core.validators import parse_int_param
from .models import FertilizerBatch, StockDispatch, DispatchItem, ASCStock, StockMovement
from .services import generate_qr_base64, confirm_dispatch_receiving

@role_required('ADMIN', 'WAREHOUSE_OFFICER', 'ASC_OFFICER', 'AUDITOR')
def inventory_list_view(request):
    """Render FEFO-ordered ASC stock and warehouse dispatches for authorized users."""
    user = request.user
    dispatches = StockDispatch.objects.select_related('warehouse', 'asc_centre', 'created_by').order_by('-dispatched_at')
    # FEFO (First-Expired-First-Out): Sort stock by expiry date.
    stocks = ASCStock.objects.select_related('asc_centre', 'batch__product').order_by('batch__expiry_date')

    # If the user is an ASC Officer, show only data related to their ASC (FR-20).
    if user.role == 'ASC_OFFICER' and user.asc_centre:
        dispatches = dispatches.filter(asc_centre=user.asc_centre)
        stocks = stocks.filter(asc_centre=user.asc_centre)

    today = timezone.localdate()
    near_expiry_threshold = today + timedelta(days=30)
    for stock in stocks:
        if stock.batch.expiry_date < today:
            stock.expiry_label = 'EXPIRED'
            stock.expiry_badge_class = 'bg-red-100 text-red-700 font-bold'
        elif stock.batch.expiry_date <= near_expiry_threshold:
            stock.expiry_label = 'ISSUE FIRST (FEFO)'
            stock.expiry_badge_class = 'bg-amber-100 text-amber-800 font-semibold'
        else:
            stock.expiry_label = ''
            stock.expiry_badge_class = ''

    is_asc_head = user.role == 'ASC_OFFICER' and getattr(user, 'is_asc_head', False)

    context = {
        'dispatches': dispatches,
        'stocks': stocks,
        'batches': FertilizerBatch.objects.select_related('warehouse', 'product').order_by('expiry_date'),
        'today': today,
        'near_expiry_threshold': near_expiry_threshold,
        'is_asc_head': is_asc_head,
    }
    return render(request, 'inventory/inventory_list.html', context)


@role_required('WAREHOUSE_OFFICER')
def create_batch_view(request):
    """Create a unique fertilizer batch and render the batch form."""
    if request.method == 'POST':
        warehouse_id = request.POST.get('warehouse')
        product_id = request.POST.get('product')
        batch_number = request.POST.get('batch_number').strip().upper()
        expiry_date = request.POST.get('expiry_date')

        if FertilizerBatch.objects.filter(batch_number=batch_number).exists():
            messages.error(request, f"Batch number '{batch_number}' already exists in the system (Business Rule 1).")
        else:
            FertilizerBatch.objects.create(
                warehouse_id=warehouse_id,
                product_id=product_id,
                batch_number=batch_number,
                expiry_date=expiry_date
            )
            messages.success(request, f"Batch '{batch_number}' was created successfully!")
            return redirect('inventory_list')

    context = {
        'warehouses': Warehouse.objects.all(),
        'products': FertilizerProduct.objects.all(),
    }
    return render(request, 'inventory/create_batch.html', context)


@role_required('WAREHOUSE_OFFICER')
def create_dispatch_view(request):
    """Create a warehouse-to-ASC dispatch and redirect to its receiving page."""
    if request.method == 'POST':
        warehouse_id = request.POST.get('warehouse')
        asc_centre_id = request.POST.get('asc_centre')
        batch_id = request.POST.get('batch')
        dispatched_bags = int(request.POST.get('dispatched_bags', 0))

        if dispatched_bags <= 0:
            messages.error(request, "The number of dispatched bags must be greater than 0.")
        else:
            dispatch = StockDispatch.objects.create(
                warehouse_id=warehouse_id,
                asc_centre_id=asc_centre_id,
                created_by=request.user
            )
            DispatchItem.objects.create(
                dispatch=dispatch,
                batch_id=batch_id,
                dispatched_bags=dispatched_bags
            )
            messages.success(request, f"Dispatch {dispatch.dispatch_reference} was created successfully!")
            return redirect('receive_dispatch', dispatch_id=dispatch.id)

    context = {
        'warehouses': Warehouse.objects.all(),
        'asc_centres': ASCCentre.objects.all(),
        'batches': FertilizerBatch.objects.select_related('product', 'warehouse').order_by('expiry_date'),
    }
    return render(request, 'inventory/create_dispatch.html', context)


@role_required('ADMIN', 'WAREHOUSE_OFFICER', 'ASC_OFFICER', 'AUDITOR')
def receive_dispatch_view(request, dispatch_id):
    """Display a dispatch and process its received, damaged, and missing quantities."""
    from accounts.permissions import can_receive_dispatch
    from accounts.decorators import forbid_response
    from django.utils.translation import gettext as _

    dispatch = get_object_or_404(
        StockDispatch.objects.select_related('warehouse', 'asc_centre', 'created_by'),
        id=dispatch_id
    )
    items = dispatch.items.select_related('batch__product').all()
    qr_base64 = generate_qr_base64(dispatch.dispatch_reference)

    if request.method == 'POST':
        if not can_receive_dispatch(request.user, dispatch):
            return forbid_response(request, _("Only officers of the destination ASC may receive a dispatch."))

        received_dict = {}
        damaged_dict = {}
        for item in items:
            received_dict[str(item.id)] = request.POST.get(f"received_{item.id}", 0)
            damaged_dict[str(item.id)] = request.POST.get(f"damaged_{item.id}", 0)

        discrepancy_reason = request.POST.get('discrepancy_reason', '').strip()

        try:
            confirm_dispatch_receiving(dispatch.id, request.user, received_dict, damaged_dict, discrepancy_reason)
            messages.success(request, f"Dispatch {dispatch.dispatch_reference} confirmed successfully and ASC usable stock updated!")
            return redirect('receive_dispatch', dispatch_id=dispatch.id)
        except ValidationError as e:
            messages.error(request, e.message)

    can_receive = can_receive_dispatch(request.user, dispatch) and dispatch.status == StockDispatch.StatusChoices.DISPATCHED
    receiving_movement = StockMovement.objects.filter(dispatch=dispatch).select_related('created_by').first()
    receiving_officer = receiving_movement.created_by if receiving_movement else None
    if not receiving_officer and dispatch.discrepancies.exists():
        receiving_officer = dispatch.discrepancies.first().recorded_by

    context = {
        'dispatch': dispatch,
        'items': items,
        'qr_base64': qr_base64,
        'discrepancies': dispatch.discrepancies.select_related('recorded_by').all(),
        'can_receive': can_receive,
        'receiving_officer': receiving_officer,
    }
    return render(request, 'inventory/receive_dispatch.html', context)


@role_required('ADMIN', 'AUDITOR', 'WAREHOUSE_OFFICER', 'ASC_OFFICER')
def discrepancy_report_view(request):
    """
    Discrepancy Report listing dispatches with damaged or missing bags.
    Filterable by ASC and date range, with running totals.
    """
    from .models import Discrepancy
    asc_id = parse_int_param(request.GET.get('asc'))
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()

    discrepancies = Discrepancy.objects.select_related(
        'dispatch__asc_centre', 'dispatch__warehouse', 'recorded_by'
    ).order_by('-created_at')

    if asc_id:
        discrepancies = discrepancies.filter(dispatch__asc_centre_id=asc_id)
    if start_date:
        discrepancies = discrepancies.filter(created_at__date__gte=start_date)
    if end_date:
        discrepancies = discrepancies.filter(created_at__date__lte=end_date)

    if request.GET.get('export') == 'csv':
        import csv
        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = 'attachment; filename="fertitracker_discrepancy_report.csv"'
        response.write('\ufeff')
        writer = csv.writer(response)
        writer.writerow([
            'Dispatch Reference', 'Warehouse', 'ASC Centre', 'Recorded By',
            'Damaged Bags', 'Missing Bags', 'Total Discrepant Bags', 'Reason / Note', 'Recorded Date'
        ])
        for d in discrepancies:
            writer.writerow([
                d.dispatch.dispatch_reference,
                d.dispatch.warehouse.name,
                d.dispatch.asc_centre.name,
                d.recorded_by.username if d.recorded_by else 'System',
                d.damaged_bags,
                d.missing_bags,
                d.damaged_bags + d.missing_bags,
                d.reason,
                d.created_at.strftime('%Y-%m-%d %H:%M')
            ])
        return response

    total_damaged = discrepancies.aggregate(total=Sum('damaged_bags'))['total'] or 0
    total_missing = discrepancies.aggregate(total=Sum('missing_bags'))['total'] or 0

    context = {
        'discrepancies': discrepancies,
        'asc_centres': ASCCentre.objects.all(),
        'selected_asc': str(asc_id) if asc_id else '',
        'start_date': start_date,
        'end_date': end_date,
        'total_damaged': total_damaged,
        'total_missing': total_missing,
    }
    return render(request, 'inventory/discrepancy_report.html', context)


@require_asc_head
def write_off_expired_stock_view(request, stock_id):
    """
    Expired Stock Write-Off Action (ASC Head only for their assigned ASC).
    Deducts expired bags using an append-only WRITE_OFF StockMovement and AuditLog.
    """
    if request.method != 'POST':
        return redirect('inventory_list')

    stock = get_object_or_404(
        ASCStock.objects.select_related('batch__product', 'asc_centre'),
        id=stock_id
    )

    if not can_write_off_stock(request.user, stock):
        return forbid_response(request, _("Only the authorized ASC Head of this ASC Centre may write off expired stock."))

    reason = request.POST.get('reason', '').strip()
    bags_input = request.POST.get('bags')
    bags_to_write_off = int(bags_input) if bags_input and bags_input.isdigit() else None

    from .services import write_off_expired_stock
    try:
        movement = write_off_expired_stock(
            stock_id=stock_id,
            head_user=request.user,
            reason=reason,
            bags_to_write_off=bags_to_write_off
        )
        messages.success(
            request,
            f"Successfully written off {movement.notes} for Batch {movement.stock.batch.batch_number}."
        )
    except ValidationError as e:
        messages.error(request, e.message)
    except Exception as e:
        messages.error(request, str(e))

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'inventory_list'
    return redirect(next_url)