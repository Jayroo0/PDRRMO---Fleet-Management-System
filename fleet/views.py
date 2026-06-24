from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.apps import apps

def repairman_dashboard(request):
    WebNotification = apps.get_model('fleet', 'WebNotification')
    Vehicle = apps.get_model('fleet', 'Vehicle')
    VehiclePart = apps.get_model('fleet', 'VehiclePart')
    VehicleIssue = apps.get_model('fleet', 'VehicleIssue')
    
    # Context queries
    active_alerts = WebNotification.objects.filter(is_resolved=False)
    all_vehicles = Vehicle.objects.all()
    all_parts = VehiclePart.objects.all()
    
    # Admin/Logistics Notification Panel items
    # Show pending custom damage reports AND recently resolved component items
    admin_pending_issues = VehicleIssue.objects.filter(status='PENDING')
    admin_resolved_alerts = WebNotification.objects.filter(is_resolved=True).order_by('-created_at')[:10]
    
    # Handle incoming mechanic damage/malfunction report forms
    if request.method == "POST" and "submit_issue" in request.POST:
        vehicle_id = request.POST.get('vehicle_id')
        issue_type = request.POST.get('issue_type')
        description = request.POST.get('description')
        mechanic_name = request.POST.get('mechanic_name', 'Garage Mechanic')
        
        target_vehicle = get_object_or_404(Vehicle, id=vehicle_id)
        
        # Create the damage report entry
        VehicleIssue.objects.create(
            vehicle=target_vehicle,
            issue_type=issue_type,
            description=description,
            reported_by=mechanic_name
        )
        
        # Automatically flag vehicle condition as under maintenance
        target_vehicle.status = 'MAINTENANCE'
        target_vehicle.save()
        return redirect('repairman_dashboard')

    current_tab = request.GET.get('tab', 'dashboard')
    
    context = {
        'current_tab': current_tab,
        'alerts': active_alerts,
        'vehicles': all_vehicles,
        'parts': all_parts,
        'admin_pending_issues': admin_pending_issues,
        'admin_resolved_alerts': admin_resolved_alerts,
    }
    return render(request, 'fleet/repairman_dashboard.html', context)


def quick_resolve_part(request, alert_id):
    WebNotification = apps.get_model('fleet', 'WebNotification')
    alert = get_object_or_404(WebNotification, id=alert_id)
    part = alert.part
    vehicle = part.vehicle
    
    if request.method == "POST":
        updated_km = request.POST.get('current_km')
        updated_hours = request.POST.get('current_hours')
        
        if updated_km: vehicle.current_odometer = int(updated_km)
        if updated_hours: vehicle.current_engine_hours = int(updated_hours)
        
        vehicle.status = 'AVAILABLE'
        vehicle.save()
        
        part.last_replaced_odometer = vehicle.current_odometer
        part.last_replaced_hours = vehicle.current_engine_hours
        part.last_replaced_date = timezone.now().date()
        part.save()
        
        # Update message to notify logistics it has been successfully addressed
        alert.is_resolved = True
        alert.message = f"🟢 RESOLVED: {part.part_name} was swapped & reset by workshop team on asset {vehicle.asset_id}."
        alert.save()
        
    return redirect('repairman_dashboard')