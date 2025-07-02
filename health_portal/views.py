from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.db import connection
import datetime
import random
import os
import json

def dictfetchall(cursor):
    """Return all rows from a cursor as a list of dictionaries"""
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def index(request):
    return render(request, 'index.html')

def get_user_info(user_id):
    """Helper function to get all information about a user from the database"""
    result = {}
    
    # Connect to database and fetch all user information
    with connection.cursor() as cursor:
        # Basic user info
        cursor.execute(
            """
            SELECT u.USER_ID, u.Govt_ID, u.Name, u.Role, u.DOB, u.Gender
            FROM USER u
            WHERE u.USER_ID = %s
            """,
            [user_id]
        )
        user_data = cursor.fetchone()
        
        if user_data:
            result['basic_info'] = {
                'user_id': user_data[0],
                'govt_id': user_data[1],
                'name': user_data[2],
                'role': user_data[3],
                'dob': user_data[4],
                'gender': user_data[5]
            }
            
            # Get address
            cursor.execute(
                """
                SELECT Street, City, State, Zip_Code
                FROM ADDRESS
                WHERE USER_ID = %s
                """,
                [user_id]
            )
            address = cursor.fetchone()
            if address:
                result['address'] = {
                    'street': address[0],
                    'city': address[1],
                    'state': address[2],
                    'zip_code': address[3]
                }
            
            # Get contact
            cursor.execute(
                """
                SELECT Mobile, Email, Alternate_Mobile, Alternate_Email
                FROM CONTACT
                WHERE USER_ID = %s
                """,
                [user_id]
            )
            contact = cursor.fetchone()
            if contact:
                result['contact'] = {
                    'mobile': contact[0],
                    'email': contact[1],
                    'alternate_mobile': contact[2],
                    'alternate_email': contact[3]
                }
            
            # Role-specific info
            role = user_data[3]
            
            if role == 'Patient':
                # Get active policies
                cursor.execute(
                    """
                    SELECT p.Policy_Number, p.Enrollment_Count
                    FROM ACTIVE_POLICIES ap
                    JOIN POLICY p ON ap.Policy_Number = p.Policy_Number
                    WHERE ap.USER_ID = %s
                    """,
                    [user_id]
                )
                policies = cursor.fetchall()
                if policies:
                    result['active_policies'] = [
                        {'policy_number': policy[0], 'enrollment_count': policy[1]}
                        for policy in policies
                    ]
                
                # Get medical history
                cursor.execute(
                    """
                    SELECT Date, Weight, Height, Blood_Pressure, Sugar
                    FROM MEDICAL_HISTORY
                    WHERE USER_ID = %s
                    """,
                    [user_id]
                )
                med_history = cursor.fetchall()
                if med_history:
                    result['medical_history'] = [
                        {
                            'date': record[0],
                            'weight': record[1],
                            'height': record[2],
                            'blood_pressure': record[3],
                            'sugar': record[4]
                        }
                        for record in med_history
                    ]
                
                # Get appointments
                cursor.execute(
                    """
                    SELECT Appointment_ID, DOCTOR_ID, HOSPITAL_ID, Date, Time, Mode, Status
                    FROM APPOINTMENTS
                    WHERE PATIENT_ID = %s
                    """,
                    [user_id]
                )
                appointments = cursor.fetchall()
                if appointments:
                    result['appointments'] = [
                        {
                            'appointment_id': appt[0],
                            'doctor_id': appt[1],
                            'hospital_id': appt[2],
                            'date': appt[3],
                            'time': appt[4],
                            'mode': appt[5],
                            'status': appt[6]
                        }
                        for appt in appointments
                    ]
            
            elif role == 'Doctor':
                # Get doctor details
                cursor.execute(
                    """
                    SELECT Specialization, License_Number
                    FROM DOCTOR
                    WHERE USER_ID = %s
                    """,
                    [user_id]
                )
                doctor_data = cursor.fetchone()
                if doctor_data:
                    result['doctor_info'] = {
                        'specialization': doctor_data[0],
                        'license_number': doctor_data[1]
                    }
                
                # Get hospital affiliations
                cursor.execute(
                    """
                    SELECT hda.Hospital_ID, u.Name, hda.Date_Of_Joining
                    FROM HOSPITAL_DOCTOR_AFFILIATION hda
                    JOIN USER u ON hda.Hospital_ID = u.USER_ID
                    WHERE hda.Doctor_ID = %s
                    """,
                    [user_id]
                )
                affiliations = cursor.fetchall()
                if affiliations:
                    result['hospital_affiliations'] = [
                        {
                            'hospital_id': aff[0],
                            'hospital_name': aff[1],
                            'date_of_joining': aff[2]
                        }
                        for aff in affiliations
                    ]
            
            elif role == 'Hospital':
                # Get hospital details
                cursor.execute(
                    """
                    SELECT Expertise, Number_Of_Beds_Available
                    FROM HOSPITAL
                    WHERE USER_ID = %s
                    """,
                    [user_id]
                )
                hospital_data = cursor.fetchone()
                if hospital_data:
                    result['hospital_info'] = {
                        'expertise': hospital_data[0],
                        'beds_available': hospital_data[1]
                    }
                
                # Get affiliated doctors
                cursor.execute(
                    """
                    SELECT d.USER_ID, u.Name, d.Specialization, hda.Date_Of_Joining
                    FROM HOSPITAL_DOCTOR_AFFILIATION hda
                    JOIN DOCTOR d ON hda.Doctor_ID = d.USER_ID
                    JOIN USER u ON d.USER_ID = u.USER_ID
                    WHERE hda.Hospital_ID = %s
                    """,
                    [user_id]
                )
                doctors = cursor.fetchall()
                if doctors:
                    result['affiliated_doctors'] = [
                        {
                            'doctor_id': doc[0],
                            'name': doc[1],
                            'specialization': doc[2],
                            'date_of_joining': doc[3]
                        }
                        for doc in doctors
                    ]
            
            elif role == 'Insurance_Provider':
                # Get policies
                cursor.execute(
                    """
                    SELECT Policy_Number, Enrollment_Count
                    FROM POLICY
                    WHERE USER_ID = %s
                    """,
                    [user_id]
                )
                policies = cursor.fetchall()
                if policies:
                    result['policies'] = [
                        {
                            'policy_number': policy[0],
                            'enrollment_count': policy[1]
                        }
                        for policy in policies
                    ]
    
    return result

def format_user_info_as_html(user_info):
    """Format user info as HTML"""
    html = "<div style='font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px;'>"
    html += "<h1 style='color: #333; text-align: center;'>User Information</h1>"
    
    if 'basic_info' in user_info:
        basic = user_info['basic_info']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Basic Information</h2>"
        html += f"<p><strong>User ID:</strong> {basic.get('user_id', 'N/A')}</p>"
        html += f"<p><strong>Government ID:</strong> {basic.get('govt_id', 'N/A')}</p>"
        html += f"<p><strong>Name:</strong> {basic.get('name', 'N/A')}</p>"
        html += f"<p><strong>Role:</strong> {basic.get('role', 'N/A')}</p>"
        html += f"<p><strong>Date of Birth:</strong> {basic.get('dob', 'N/A')}</p>"
        html += f"<p><strong>Gender:</strong> {basic.get('gender', 'N/A')}</p>"
        html += "</div>"
    
    if 'address' in user_info:
        addr = user_info['address']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Address</h2>"
        html += f"<p><strong>Street:</strong> {addr.get('street', 'N/A')}</p>"
        html += f"<p><strong>City:</strong> {addr.get('city', 'N/A')}</p>"
        html += f"<p><strong>State:</strong> {addr.get('state', 'N/A')}</p>"
        html += f"<p><strong>Zip Code:</strong> {addr.get('zip_code', 'N/A')}</p>"
        html += "</div>"
    
    if 'contact' in user_info:
        contact = user_info['contact']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Contact Information</h2>"
        html += f"<p><strong>Mobile:</strong> {contact.get('mobile', 'N/A')}</p>"
        html += f"<p><strong>Email:</strong> {contact.get('email', 'N/A')}</p>"
        html += f"<p><strong>Alternate Mobile:</strong> {contact.get('alternate_mobile', 'N/A')}</p>"
        html += f"<p><strong>Alternate Email:</strong> {contact.get('alternate_email', 'N/A')}</p>"
        html += "</div>"
    
    # Role-specific information
    if 'doctor_info' in user_info:
        doctor = user_info['doctor_info']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Doctor Information</h2>"
        html += f"<p><strong>Specialization:</strong> {doctor.get('specialization', 'N/A')}</p>"
        html += f"<p><strong>License Number:</strong> {doctor.get('license_number', 'N/A')}</p>"
        html += "</div>"
    
    if 'hospital_affiliations' in user_info:
        affiliations = user_info['hospital_affiliations']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Hospital Affiliations</h2>"
        if affiliations:
            html += "<table style='width: 100%; border-collapse: collapse;'>"
            html += "<tr style='background-color: #2c5282; color: white;'><th style='padding: 10px; text-align: left;'>Hospital Name</th><th style='padding: 10px; text-align: left;'>Date of Joining</th></tr>"
            for aff in affiliations:
                html += f"<tr style='border-bottom: 1px solid #ddd;'><td style='padding: 8px;'>{aff.get('hospital_name', 'N/A')}</td><td style='padding: 8px;'>{aff.get('date_of_joining', 'N/A')}</td></tr>"
            html += "</table>"
        else:
            html += "<p>No hospital affiliations found.</p>"
        html += "</div>"
    
    if 'hospital_info' in user_info:
        hospital = user_info['hospital_info']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Hospital Information</h2>"
        html += f"<p><strong>Expertise:</strong> {hospital.get('expertise', 'N/A')}</p>"
        html += f"<p><strong>Available Beds:</strong> {hospital.get('beds_available', 'N/A')}</p>"
        html += "</div>"
    
    if 'affiliated_doctors' in user_info:
        doctors = user_info['affiliated_doctors']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Affiliated Doctors</h2>"
        if doctors:
            html += "<table style='width: 100%; border-collapse: collapse;'>"
            html += "<tr style='background-color: #2c5282; color: white;'><th style='padding: 10px; text-align: left;'>Name</th><th style='padding: 10px; text-align: left;'>Specialization</th><th style='padding: 10px; text-align: left;'>Date of Joining</th></tr>"
            for doc in doctors:
                html += f"<tr style='border-bottom: 1px solid #ddd;'><td style='padding: 8px;'>{doc.get('name', 'N/A')}</td><td style='padding: 8px;'>{doc.get('specialization', 'N/A')}</td><td style='padding: 8px;'>{doc.get('date_of_joining', 'N/A')}</td></tr>"
            html += "</table>"
        else:
            html += "<p>No affiliated doctors found.</p>"
        html += "</div>"
    
    if 'active_policies' in user_info:
        policies = user_info['active_policies']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Active Policies</h2>"
        if policies:
            html += "<table style='width: 100%; border-collapse: collapse;'>"
            html += "<tr style='background-color: #2c5282; color: white;'><th style='padding: 10px; text-align: left;'>Policy Number</th><th style='padding: 10px; text-align: left;'>Enrollment Count</th></tr>"
            for policy in policies:
                html += f"<tr style='border-bottom: 1px solid #ddd;'><td style='padding: 8px;'>{policy.get('policy_number', 'N/A')}</td><td style='padding: 8px;'>{policy.get('enrollment_count', 'N/A')}</td></tr>"
            html += "</table>"
        else:
            html += "<p>No active policies found.</p>"
        html += "</div>"
    
    if 'medical_history' in user_info:
        history = user_info['medical_history']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Medical History</h2>"
        if history:
            html += "<table style='width: 100%; border-collapse: collapse;'>"
            html += "<tr style='background-color: #2c5282; color: white;'><th style='padding: 10px; text-align: left;'>Date</th><th style='padding: 10px; text-align: left;'>Weight</th><th style='padding: 10px; text-align: left;'>Height</th><th style='padding: 10px; text-align: left;'>Blood Pressure</th><th style='padding: 10px; text-align: left;'>Sugar</th></tr>"
            for record in history:
                html += f"<tr style='border-bottom: 1px solid #ddd;'><td style='padding: 8px;'>{record.get('date', 'N/A')}</td><td style='padding: 8px;'>{record.get('weight', 'N/A')}</td><td style='padding: 8px;'>{record.get('height', 'N/A')}</td><td style='padding: 8px;'>{record.get('blood_pressure', 'N/A')}</td><td style='padding: 8px;'>{record.get('sugar', 'N/A')}</td></tr>"
            html += "</table>"
        else:
            html += "<p>No medical history records found.</p>"
        html += "</div>"
    
    if 'appointments' in user_info:
        appointments = user_info['appointments']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Appointments</h2>"
        if appointments:
            html += "<table style='width: 100%; border-collapse: collapse;'>"
            html += "<tr style='background-color: #2c5282; color: white;'><th style='padding: 10px; text-align: left;'>ID</th><th style='padding: 10px; text-align: left;'>Date</th><th style='padding: 10px; text-align: left;'>Time</th><th style='padding: 10px; text-align: left;'>Mode</th><th style='padding: 10px; text-align: left;'>Status</th></tr>"
            for appt in appointments:
                html += f"<tr style='border-bottom: 1px solid #ddd;'><td style='padding: 8px;'>{appt.get('appointment_id', 'N/A')}</td><td style='padding: 8px;'>{appt.get('date', 'N/A')}</td><td style='padding: 8px;'>{appt.get('time', 'N/A')}</td><td style='padding: 8px;'>{appt.get('mode', 'N/A')}</td><td style='padding: 8px;'>{appt.get('status', 'N/A')}</td></tr>"
            html += "</table>"
        else:
            html += "<p>No appointments found.</p>"
        html += "</div>"
    
    if 'policies' in user_info:
        policies = user_info['policies']
        html += "<div style='background-color: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px;'>"
        html += f"<h2 style='color: #2c5282;'>Policies</h2>"
        if policies:
            html += "<table style='width: 100%; border-collapse: collapse;'>"
            html += "<tr style='background-color: #2c5282; color: white;'><th style='padding: 10px; text-align: left;'>Policy Number</th><th style='padding: 10px; text-align: left;'>Enrollment Count</th></tr>"
            for policy in policies:
                html += f"<tr style='border-bottom: 1px solid #ddd;'><td style='padding: 8px;'>{policy.get('policy_number', 'N/A')}</td><td style='padding: 8px;'>{policy.get('enrollment_count', 'N/A')}</td></tr>"
            html += "</table>"
        else:
            html += "<p>No policies found.</p>"
        html += "</div>"
    
    html += "</div>"
    return html

def login_success(request):
    """View for successful login with user information"""
    # For testing purposes, we'll use user_id = 2 (bobp)
    user_id = request.GET.get('user_id', 2)  # Default to user_id 2 if not specified
    
    user_info = get_user_info(user_id)
    html_content = format_user_info_as_html(user_info)
    
    return HttpResponse(html_content)

def register_success(request):
    """View for successful registration"""
    return HttpResponse("<h1>Registration Successful!</h1><p>You have successfully registered with the Health Portal.</p>")

def patient_dashboard_default(request):
    """Default patient dashboard view when no user_id is provided"""
    # This gets the user_id from localStorage in the frontend
    return HttpResponse("<h1>Patient Dashboard</h1><p>Welcome to your dashboard. Your user details will be loaded from your stored credentials.</p>")

def patient_dashboard(request, user_id):
    """View for patient dashboard with appointments"""
    # Get the active section from query parameters, default to 'overview'
    active_section = request.GET.get('section', 'overview')
    
    # Get basic user info
    user_info = get_user_info(user_id)
    
    # Get sort parameter from request (default to 'earliest')
    sort_order = request.GET.get('sort', 'earliest')
    
    # Check if coming from a successful booking
    booking_success = request.GET.get('booking_success', 'false') == 'true'
    
    # Get appointments using the same query as the API
    appointments = {}
    appointments['upcoming'] = []
    appointments['missed'] = []
    
    # Initialize claims summary
    claims_summary = {
        'total_count': 0,
        'total_amount': 0,
        'approved_count': 0,
        'approved_amount': 0,
        'pending_count': 0,
        'pending_amount': 0,
        'rejected_count': 0,
        'rejected_amount': 0,
        'recent_claims': []
    }
    
    with connection.cursor() as cursor:
        # Fetch data based on the active section to improve performance
        
        # Only fetch appointments if viewing overview or appointments section
        if active_section in ['overview', 'appointments']:
            # Fetch all appointments for this patient with doctor and hospital details
            # Use ORDER BY to sort based on user preference
            sort_sql = "a.Date ASC, a.Time ASC" if sort_order == 'earliest' else "a.Date DESC, a.Time DESC"
            
            cursor.execute(
                f"""
                SELECT 
                    a.Appointment_ID,
                    a.Date,
                    a.Time,
                    a.Mode,
                    a.Status,
                    d.USER_ID as Doctor_ID,
                    du.Name as Doctor_Name,
                    d.Specialization as Doctor_Specialization,
                    h.USER_ID as Hospital_ID,
                    hu.Name as Hospital_Name
                FROM APPOINTMENTS a
                LEFT JOIN DOCTOR d ON a.DOCTOR_ID = d.USER_ID
                LEFT JOIN USER du ON d.USER_ID = du.USER_ID
                LEFT JOIN HOSPITAL h ON a.HOSPITAL_ID = h.USER_ID
                LEFT JOIN USER hu ON h.USER_ID = hu.USER_ID
                WHERE a.PATIENT_ID = %s
                ORDER BY {sort_sql}
                """,
                [user_id]
            )
            
            all_appointments = dictfetchall(cursor)
            
            # Debug print
            print(f"Found {len(all_appointments)} appointments for patient {user_id}")
            print(all_appointments)
            
            # Organize appointments by status
            for appointment in all_appointments:
                status = appointment.get('Status')
                
                # For debugging, print each appointment and its status
                print(f"Appointment ID: {appointment.get('Appointment_ID')}, Status: {status}")
                
                if status in ['Scheduled', 'Confirmed']:
                    appointments['upcoming'].append(appointment)
                elif status in ['Missed', 'Pending', 'Completed', 'Cancelled']:
                    appointments['missed'].append(appointment)
                else:
                    # For any other status, add to upcoming for now
                    appointments['upcoming'].append(appointment)
        
        # Only fetch claims if viewing overview or claims section
        if active_section in ['overview', 'claims']:
            # Fetch insurance claim summary
            cursor.execute(
                """
                SELECT 
                    COUNT(*) as total_count,
                    COALESCE(SUM(c.Amount_Covered), 0) as total_amount
                FROM CLAIM c
                JOIN ACTIVE_POLICIES ap ON c.Policy_Number = ap.Policy_Number
                WHERE ap.USER_ID = %s
                """,
                [user_id]
            )
            totals = cursor.fetchone()
            if totals:
                claims_summary['total_count'] = totals[0]
                claims_summary['total_amount'] = totals[1]
            
            # Get claims by status
            cursor.execute(
                """
                SELECT 
                    c.Status,
                    COUNT(*) as count,
                    COALESCE(SUM(c.Amount_Covered), 0) as amount
                FROM CLAIM c
                JOIN ACTIVE_POLICIES ap ON c.Policy_Number = ap.Policy_Number
                WHERE ap.USER_ID = %s
                GROUP BY c.Status
                """,
                [user_id]
            )
            status_results = dictfetchall(cursor)
            
            # Map results to summary dictionary
            for result in status_results:
                status = result.get('Status')
                if status == 'Approved':
                    claims_summary['approved_count'] = result.get('count', 0)
                    claims_summary['approved_amount'] = result.get('amount', 0)
                elif status == 'Pending':
                    claims_summary['pending_count'] = result.get('count', 0)
                    claims_summary['pending_amount'] = result.get('amount', 0)
                elif status == 'Rejected':
                    claims_summary['rejected_count'] = result.get('count', 0)
                    claims_summary['rejected_amount'] = result.get('amount', 0)
            
            # Get recent claims with details
            cursor.execute(
                """
                SELECT 
                    c.CLAIM_ID,
                    c.PATIENT_ID,
                    c.HOSPITAL_ID,
                    h_user.Name as Hospital_Name,
                    d.USER_ID as Doctor_ID,
                    d_user.Name as Doctor_Name,
                    c.Claim_Date,
                    c.Amount_Covered,
                    c.Status,
                    c.Policy_Number,
                    c.INSURANCE_PROVIDER_ID,
                    ip_user.Name as Provider_Name
                FROM CLAIM c
                JOIN ACTIVE_POLICIES ap ON c.Policy_Number = ap.Policy_Number
                JOIN POLICY p ON c.Policy_Number = p.Policy_Number
                JOIN USER ip_user ON c.INSURANCE_PROVIDER_ID = ip_user.USER_ID
                LEFT JOIN USER h_user ON c.HOSPITAL_ID = h_user.USER_ID
                LEFT JOIN HOSPITAL h ON c.HOSPITAL_ID = h.USER_ID
                LEFT JOIN DOCTOR d ON h.USER_ID = d.USER_ID
                LEFT JOIN USER d_user ON d.USER_ID = d_user.USER_ID
                WHERE ap.USER_ID = %s
                ORDER BY c.Claim_Date DESC
                LIMIT 2
                """,
                [user_id]
            )
            claims_summary['recent_claims'] = dictfetchall(cursor)
    
    # Generate HTML for the dashboard
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Patient Dashboard</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                line-height: 1.6;
                margin: 0;
                padding: 0;
                background-color: #f5f5f5;
                color: #333;
            }
            .container {
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
            }
            .header {
                background-color: #2c5282;
                color: white;
                padding: 20px;
                text-align: center;
                border-radius: 5px 5px 0 0;
                margin-bottom: 20px;
            }
            .user-info, .claim-summary, .claim-details {
                background-color: white;
                padding: 20px;
                border-radius: 5px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                margin-bottom: 20px;
            }
            .appointments {
                display: flex;
                flex-wrap: wrap;
                gap: 20px;
                margin-bottom: 20px;
            }
            .appointment-section, .claim-stats {
                flex: 1;
                background-color: white;
                padding: 20px;
                border-radius: 5px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                min-width: 300px;
            }
            .appointment-card, .claim-card {
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 15px;
                margin-bottom: 15px;
            }
            .upcoming {
                border-left: 4px solid #38a169;
            }
            .missed {
                border-left: 4px solid #e53e3e;
            }
            .approved {
                border-left: 4px solid #38a169;
            }
            .pending {
                border-left: 4px solid #f6ad55;
            }
            .rejected {
                border-left: 4px solid #e53e3e;
            }
            .appointment-title, .claim-title {
                font-weight: bold;
                margin-bottom: 10px;
            }
            .appointment-details, .claim-details {
                margin-bottom: 5px;
            }
            .section-title {
                color: #2c5282;
                border-bottom: 2px solid #2c5282;
                padding-bottom: 5px;
                margin-bottom: 20px;
            }
            .info-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
                gap: 10px;
            }
            .info-item, .stat-item {
                background-color: #f5f5f5;
                padding: 15px;
                border-radius: 5px;
            }
            .info-label, .stat-label {
                font-weight: bold;
                color: #2c5282;
            }
            .stat-value {
                font-size: 24px;
                margin-top: 5px;
            }
            .back-button {
                display: inline-block;
                background-color: #2c5282;
                color: white;
                padding: 10px 15px;
                text-decoration: none;
                border-radius: 5px;
                margin-bottom: 20px;
            }
            .empty-message {
                font-style: italic;
                color: #666;
            }
            .sort-options {
                margin-bottom: 20px;
                display: flex;
                gap: 10px;
            }
            .sort-button {
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 5px 10px;
                cursor: pointer;
                transition: background-color 0.3s;
                text-decoration: none;
                color: #333;
            }
            .sort-button:hover {
                background-color: #e0e0e0;
            }
            .sort-button.active {
                background-color: #2c5282;
                color: white;
            }
            .action-buttons {
                margin-bottom: 20px;
                display: flex;
                gap: 10px;
            }
            .action-button {
                background-color: #38a169;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px 15px;
                text-decoration: none;
                font-weight: bold;
                display: inline-block;
            }
            .action-button:hover {
                background-color: #2f855a;
            }
            .logout-button {
                background-color: #e53e3e;
            }
            .logout-button:hover {
                background-color: #c53030;
            }
            .success-message {
                background-color: #d4edda;
                color: #155724;
                padding: 15px;
                border-radius: 5px;
                margin-bottom: 20px;
                border: 1px solid #c3e6cb;
            }
            .progress-container {
                width: 100%;
                background-color: #e9ecef;
                border-radius: 5px;
                margin-top: 5px;
            }
            .progress-bar {
                height: 8px;
                border-radius: 5px;
            }
            .progress-approved {
                background-color: #38a169;
            }
            .progress-pending {
                background-color: #f6ad55;
            }
            .progress-rejected {
                background-color: #e53e3e;
            }
            /* Navigation styles */
            nav {
                background-color: #2c5282;
                padding: 10px;
                border-radius: 5px;
                margin-bottom: 20px;
            }
            nav ul {
                display: flex;
                list-style-type: none;
                margin: 0;
                padding: 0;
                justify-content: center;
            }
            nav li {
                margin: 0 10px;
            }
            nav a {
                color: white;
                text-decoration: none;
                padding: 8px 15px;
                border-radius: 5px;
                transition: background-color 0.3s;
            }
            nav a:hover {
                background-color: rgba(255, 255, 255, 0.2);
            }
            nav a.active {
                background-color: white;
                color: #2c5282;
                font-weight: bold;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Patient Dashboard</h1>
                <p>Welcome, """ + user_info.get('basic_info', {}).get('name', 'Patient') + """</p>
            </div>
            <a href="/" class="back-button">← Back to Home</a>
            
            """
    
    # Show success message if booking was successful
    if booking_success:
        html += """
            <div class="success-message">
                <strong>Success!</strong> Your appointment has been booked successfully.
            </div>
            """
            
    html += """
            <!-- Navigation menu -->
            <nav>
                <ul>
                    <li><a href="?section=overview" class=" """ + ("active" if active_section == "overview" else "") + """">Overview</a></li>
                    <li><a href="?section=profile" class=" """ + ("active" if active_section == "profile" else "") + """">Profile</a></li>
                    <li><a href="?section=appointments" class=" """ + ("active" if active_section == "appointments" else "") + """">Appointments</a></li>
                    <li><a href="?section=claims" class=" """ + ("active" if active_section == "claims" else "") + """">Claims</a></li>
                    <li><a href="?section=medical" class=" """ + ("active" if active_section == "medical" else "") + """">Medical History</a></li>
                </ul>
            </nav>
            
            <div class="action-buttons">
                <a href="/patient/book-appointment/""" + str(user_id) + """/" class="action-button">Book New Appointment</a>
                <a href="/" class="action-button logout-button">Logout</a>
            </div>
            """
            
    # Show personal information in overview or profile section
    if (active_section in ['overview', 'profile']) and 'basic_info' in user_info:
        html += """
            <div class="user-info">
                <h2 class="section-title">Personal Information</h2>
                <div class="info-grid">
        """
        
        basic = user_info['basic_info']
        for key, value in basic.items():
            if key != 'name':  # Skip name as it's already displayed in the header
                html += f"""
                <div class="info-item">
                    <div class="info-label">{key.replace('_', ' ').title()}</div>
                    <div>{value}</div>
                </div>
                """
        
        html += """
                </div>
            </div>
        """
    
    html += """
            <div class="action-buttons">
                <a href="/patient/book-appointment/""" + str(user_id) + """/" class="action-button">Book New Appointment</a>
            </div>
            
            """
    
    # Add address and contact info if viewing profile section
    if active_section in ['profile'] and ('address' in user_info or 'contact' in user_info):
        html += """
            <div class="user-info">
                <h2 class="section-title">Contact Information</h2>
                <div class="info-grid">
        """
        
        if 'address' in user_info:
            for address_item in user_info['address']:
                if isinstance(address_item, dict):
                    for key, value in address_item.items():
                        html += f"""
                        <div class="info-item">
                            <div class="info-label">{key.replace('_', ' ').title()}</div>
                            <div>{value}</div>
                        </div>
                        """
        
        if 'contact' in user_info:
            for contact_item in user_info['contact']:
                if isinstance(contact_item, dict):
                    for key, value in contact_item.items():
                        html += f"""
                        <div class="info-item">
                            <div class="info-label">{key.replace('_', ' ').title()}</div>
                            <div>{value}</div>
                        </div>
                        """
        
        html += """
                </div>
            </div>
        """
    
    # Add appointments section if viewing overview or appointments section
    if active_section in ['overview', 'appointments']:
        # If we're in the appointments section, add sort options
        if active_section == 'appointments':
            html += """
            <div class="sort-options">
                <span>Sort by: </span>
                <a href="?section=appointments&sort=earliest" class="sort-button """ + ("active" if sort_order == "earliest" else "") + """">Earliest First</a>
                <a href="?section=appointments&sort=latest" class="sort-button """ + ("active" if sort_order == "latest" else "") + """">Latest First</a>
            </div>
            """
        
        html += """
            <div class="appointments">
                <div class="appointment-section">
                    <h2 class="section-title">Upcoming Appointments</h2>
        """
        
        if appointments['upcoming']:
            for appt in appointments['upcoming']:
                # Format date and time
                appt_date = appt.get('Date')
                appt_time = appt.get('Time')
                
                formatted_date = appt_date.strftime('%B %d, %Y') if appt_date else 'N/A'
                formatted_time = appt_time.strftime('%I:%M %p') if appt_time else 'N/A'
                
                html += f"""
                <div class="appointment-card upcoming">
                    <div class="appointment-title">{appt.get('Doctor_Name', 'Unknown Doctor')} - {appt.get('Doctor_Specialization', 'Unknown Specialization')}</div>
                    <div class="appointment-details">Hospital: {appt.get('Hospital_Name', 'Unknown Hospital')}</div>
                    <div class="appointment-details">Date: {formatted_date}</div>
                    <div class="appointment-details">Time: {formatted_time}</div>
                    <div class="appointment-details">Mode: {appt.get('Mode', 'In-person')}</div>
                    <div class="appointment-details">Status: {appt.get('Status', 'Scheduled')}</div>
                </div>
                """
        else:
            html += """
            <div class="empty-message">No upcoming appointments.</div>
            """
        
        html += """
                </div>
                
                <div class="appointment-section">
                    <h2 class="section-title">Past Appointments</h2>
        """
        
        if appointments['missed']:
            for appt in appointments['missed']:
                # Format date and time
                appt_date = appt.get('Date')
                appt_time = appt.get('Time')
                
                formatted_date = appt_date.strftime('%B %d, %Y') if appt_date else 'N/A'
                formatted_time = appt_time.strftime('%I:%M %p') if appt_time else 'N/A'
                
                html += f"""
                <div class="appointment-card missed">
                    <div class="appointment-title">{appt.get('Doctor_Name', 'Unknown Doctor')} - {appt.get('Doctor_Specialization', 'Unknown Specialization')}</div>
                    <div class="appointment-details">Hospital: {appt.get('Hospital_Name', 'Unknown Hospital')}</div>
                    <div class="appointment-details">Date: {formatted_date}</div>
                    <div class="appointment-details">Time: {formatted_time}</div>
                    <div class="appointment-details">Mode: {appt.get('Mode', 'In-person')}</div>
                    <div class="appointment-details">Status: {appt.get('Status', 'Completed')}</div>
                </div>
                """
        else:
            html += """
            <div class="empty-message">No past appointments.</div>
            """
        
        html += """
                </div>
            </div>
        """
    
    # Add claims section if viewing overview or claims section
    if active_section in ['overview', 'claims']:
        html += """
            <div class="claim-summary">
                <h2 class="section-title">Insurance Claims Summary</h2>
                <div class="claim-stats">
        """
        
        # Display claim statistics
        html += f"""
                    <div class="stat-item">
                        <div class="stat-label">Total Claims</div>
                        <div class="stat-value">{claims_summary['total_count']}</div>
                        <div>Total Amount: ${claims_summary['total_amount']}</div>
                    </div>
                    
                    <div class="stat-item approved">
                        <div class="stat-label">Approved Claims</div>
                        <div class="stat-value">{claims_summary['approved_count']}</div>
                        <div>Amount Covered: ${claims_summary['approved_amount']}</div>
                        <div class="progress-container">
                            <div class="progress-bar progress-approved" style="width: {(claims_summary['approved_count'] / max(claims_summary['total_count'], 1)) * 100}%"></div>
                        </div>
                    </div>
                    
                    <div class="stat-item pending">
                        <div class="stat-label">Pending Claims</div>
                        <div class="stat-value">{claims_summary['pending_count']}</div>
                        <div>Amount Pending: ${claims_summary['pending_amount']}</div>
                        <div class="progress-container">
                            <div class="progress-bar progress-pending" style="width: {(claims_summary['pending_count'] / max(claims_summary['total_count'], 1)) * 100}%"></div>
                        </div>
                    </div>
                    
                    <div class="stat-item rejected">
                        <div class="stat-label">Rejected Claims</div>
                        <div class="stat-value">{claims_summary['rejected_count']}</div>
                        <div>Amount Rejected: ${claims_summary['rejected_amount']}</div>
                        <div class="progress-container">
                            <div class="progress-bar progress-rejected" style="width: {(claims_summary['rejected_count'] / max(claims_summary['total_count'], 1)) * 100}%"></div>
                        </div>
                    </div>
                </div>
        """
        
        if claims_summary['recent_claims']:
            html += """
                <h3 class="section-title">Recent Claims</h3>
            """
            
            for claim in claims_summary['recent_claims']:
                claim_date = claim.get('Claim_Date')
                formatted_date = claim_date.strftime('%B %d, %Y') if claim_date else 'N/A'
                
                status_class = ''
                if claim.get('Status') == 'Approved':
                    status_class = 'approved'
                elif claim.get('Status') == 'Pending':
                    status_class = 'pending'
                elif claim.get('Status') == 'Rejected':
                    status_class = 'rejected'
                
                html += f"""
                <div class="claim-card {status_class}">
                    <div class="claim-title">Claim ID: {claim.get('CLAIM_ID', 'N/A')}</div>
                    <div class="claim-details">Date: {formatted_date}</div>
                    <div class="claim-details">Hospital: {claim.get('Hospital_Name', 'N/A')}</div>
                    <div class="claim-details">Doctor: {claim.get('Doctor_Name', 'N/A')}</div>
                    <div class="claim-details">Insurance Provider: {claim.get('Provider_Name', 'N/A')}</div>
                    <div class="claim-details">Policy Number: {claim.get('Policy_Number', 'N/A')}</div>
                    <div class="claim-details">Amount Covered: ${claim.get('Amount_Covered', '0.00')}</div>
                    <div class="claim-details">Status: {claim.get('Status', 'Unknown')}</div>
                </div>
                """
        else:
            html += """
                <div class="empty-message">No recent claims found.</div>
            """
            
        html += """
            </div>
        """
    
    # Add medical history section if viewing the medical section
    if active_section == 'medical':
        html += """
            <div class="user-info">
                <h2 class="section-title">Medical History</h2>
                <p>This section will display your medical history records and prescriptions.</p>
                <!-- You can add actual medical history data here in the future -->
                <div class="empty-message">No medical history records available at this time.</div>
            </div>
        """
    
    html += """
        </div>
    </body>
    </html>
    """
    
    return HttpResponse(html)

def doctor_dashboard(request, user_id):
    """View for doctor dashboard with appointments and information"""
    # Get basic user info using the existing helper function
    user_info = get_user_info(user_id)
    
    # Get sort parameter from request (default to 'earliest')
    sort_order = request.GET.get('sort', 'earliest')
    
    # Initialize empty appointment lists
    appointments = {
        'upcoming': [],
        'past': [],
        'weekly': []  # For the weekly appointments dashboard
    }
    
    # Initialize doctor stats
    doctor_stats = {
        'total_appointments': 0,
        'completed_appointments': 0,
        'upcoming_appointments': 0,
        'affiliated_hospitals': 0,
        'recent_appointments': []
    }
    
    with connection.cursor() as cursor:
        # Fetch all appointments for this doctor with patient and hospital details
        sort_sql = "a.Date ASC, a.Time ASC" if sort_order == 'earliest' else "a.Date DESC, a.Time DESC"
        
        cursor.execute(
            f"""
            SELECT 
                a.Appointment_ID,
                a.Date,
                a.Time,
                a.Mode,
                a.Status,
                a.PATIENT_ID as Patient_ID,
                pu.Name as Patient_Name,
                h.USER_ID as Hospital_ID,
                hu.Name as Hospital_Name
            FROM APPOINTMENTS a
            LEFT JOIN USER pu ON a.PATIENT_ID = pu.USER_ID
            LEFT JOIN HOSPITAL h ON a.HOSPITAL_ID = h.USER_ID
            LEFT JOIN USER hu ON h.USER_ID = hu.USER_ID
            WHERE a.DOCTOR_ID = %s
            ORDER BY {sort_sql}
            """,
            [user_id]
        )
        
        all_appointments = dictfetchall(cursor)
        
        # Organize appointments by status
        for appointment in all_appointments:
            status = appointment.get('Status')
            
            if status in ['Scheduled', 'Confirmed']:
                appointments['upcoming'].append(appointment)
                doctor_stats['upcoming_appointments'] += 1
            elif status in ['Completed']:
                appointments['past'].append(appointment)
                doctor_stats['completed_appointments'] += 1
            else:
                # For any other status (Missed, Cancelled, etc.), add to past
                appointments['past'].append(appointment)
            
            # Count all appointments
            doctor_stats['total_appointments'] += 1
        
        # Get recent appointments (last 5)
        doctor_stats['recent_appointments'] = all_appointments[:5] if all_appointments else []
        
        # Count affiliated hospitals
        cursor.execute(
            """
            SELECT COUNT(DISTINCT Hospital_ID) as hospital_count
            FROM HOSPITAL_DOCTOR_AFFILIATION
            WHERE Doctor_ID = %s
            """,
            [user_id]
        )
        result = cursor.fetchone()
        if result:
            doctor_stats['affiliated_hospitals'] = result[0]
        
        # Get patient count (unique patients)
        cursor.execute(
            """
            SELECT COUNT(DISTINCT PATIENT_ID) as patient_count
            FROM APPOINTMENTS
            WHERE DOCTOR_ID = %s
            """,
            [user_id]
        )
        result = cursor.fetchone()
        if result:
            doctor_stats['patient_count'] = result[0]
            
        # Get appointments for the current week (next 7 days)
        cursor.execute(
            """
            SELECT 
                a.Appointment_ID,
                a.Date,
                a.Time,
                a.Mode,
                a.Status,
                a.PATIENT_ID as Patient_ID,
                pu.Name as Patient_Name,
                pu.DOB as Patient_DOB,
                TIMESTAMPDIFF(YEAR, pu.DOB, CURDATE()) as Patient_Age,
                h.USER_ID as Hospital_ID,
                hu.Name as Hospital_Name,
                DAYNAME(a.Date) as Day_Of_Week
            FROM APPOINTMENTS a
            JOIN USER pu ON a.PATIENT_ID = pu.USER_ID
            LEFT JOIN HOSPITAL h ON a.HOSPITAL_ID = h.USER_ID
            LEFT JOIN USER hu ON h.USER_ID = hu.USER_ID
            WHERE 
                a.DOCTOR_ID = %s
                AND a.Date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)
                AND a.Status IN ('Scheduled', 'Confirmed')
            ORDER BY a.Date ASC, a.Time ASC
            """,
            [user_id]
        )
        
        appointments['weekly'] = dictfetchall(cursor)
        
        # Group appointments by day of week
        weekly_appointments_by_day = {}
        for appt in appointments['weekly']:
            day = appt.get('Day_Of_Week', 'Unknown')
            if day not in weekly_appointments_by_day:
                weekly_appointments_by_day[day] = []
            weekly_appointments_by_day[day].append(appt)
        
        # Sort days of week in correct order
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        # Reorder the weekly appointments by day
        ordered_weekly = []
        for day in day_order:
            if day in weekly_appointments_by_day:
                ordered_weekly.append({
                    'day': day,
                    'appointments': weekly_appointments_by_day[day]
                })
        
        appointments['weekly_by_day'] = ordered_weekly
    
    # Generate HTML for the dashboard
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Doctor Dashboard</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                line-height: 1.6;
                margin: 0;
                padding: 0;
                background-color: #f5f5f5;
                color: #333;
            }
            .container {
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
            }
            .header {
                background-color: #2c5282;
                color: white;
                padding: 20px;
                text-align: center;
                border-radius: 5px 5px 0 0;
                margin-bottom: 20px;
            }
            .doctor-info, .stats-container, .weekly-dashboard {
                background-color: white;
                padding: 20px;
                border-radius: 5px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                margin-bottom: 20px;
            }
            .appointments {
                display: flex;
                flex-wrap: wrap;
                gap: 20px;
                margin-bottom: 20px;
            }
            .appointment-section {
                flex: 1;
                background-color: white;
                padding: 20px;
                border-radius: 5px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                min-width: 300px;
            }
            .appointment-card {
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 15px;
                margin-bottom: 15px;
            }
            .upcoming {
                border-left: 4px solid #38a169;
            }
            .past {
                border-left: 4px solid #e53e3e;
            }
            .appointment-title {
                font-weight: bold;
                margin-bottom: 10px;
            }
            .appointment-details {
                margin-bottom: 5px;
            }
            .section-title {
                color: #2c5282;
                border-bottom: 2px solid #2c5282;
                padding-bottom: 5px;
                margin-bottom: 20px;
            }
            .info-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
                gap: 10px;
            }
            .info-item, .stat-item {
                background-color: #f5f5f5;
                padding: 15px;
                border-radius: 5px;
            }
            .info-label, .stat-label {
                font-weight: bold;
                color: #2c5282;
            }
            .stat-value {
                font-size: 24px;
                margin-top: 5px;
            }
            .back-button {
                display: inline-block;
                background-color: #2c5282;
                color: white;
                padding: 10px 15px;
                text-decoration: none;
                border-radius: 5px;
                margin-bottom: 20px;
            }
            .empty-message {
                font-style: italic;
                color: #666;
            }
            .sort-options {
                margin-bottom: 20px;
                display: flex;
                gap: 10px;
            }
            .sort-button {
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 5px 10px;
                cursor: pointer;
                transition: background-color 0.3s;
                text-decoration: none;
                color: #333;
            }
            .sort-button:hover {
                background-color: #e0e0e0;
            }
            .sort-button.active {
                background-color: #2c5282;
                color: white;
            }
            .hospital-affiliation {
                margin-bottom: 10px;
                padding: 10px;
                background-color: #f9f9f9;
                border-radius: 5px;
                border-left: 4px solid #2c5282;
            }
            .tab-container {
                margin-bottom: 20px;
            }
            .tab {
                display: inline-block;
                padding: 10px 20px;
                cursor: pointer;
                border: 1px solid #ddd;
                background-color: #f5f5f5;
                border-radius: 5px 5px 0 0;
                border-bottom: none;
                margin-right: 5px;
            }
            .tab.active {
                background-color: white;
                border-bottom: 1px solid white;
                margin-bottom: -1px;
            }
            .tab-content {
                border: 1px solid #ddd;
                padding: 15px;
                border-radius: 0 5px 5px 5px;
                background-color: white;
            }
            .day-container {
                margin-bottom: 20px;
            }
            .day-header {
                background-color: #2c5282;
                color: white;
                padding: 10px 15px;
                border-radius: 5px 5px 0 0;
                font-weight: bold;
            }
            .day-body {
                border: 1px solid #ddd;
                border-top: none;
                border-radius: 0 0 5px 5px;
                padding: 15px;
            }
            .weekly-appointment {
                display: flex;
                flex-wrap: wrap;
                border-bottom: 1px solid #eee;
                padding: 10px 0;
            }
            .weekly-appointment:last-child {
                border-bottom: none;
            }
            .time-slot {
                width: 80px;
                font-weight: bold;
                color: #2c5282;
            }
            .patient-info {
                flex: 1;
                min-width: 200px;
            }
            .appointment-actions {
                width: 100px;
                display: flex;
                align-items: center;
            }
            .action-button {
                background-color: #4299e1;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 3px;
                cursor: pointer;
                font-size: 12px;
                text-decoration: none;
                display: inline-block;
            }
            .highlight {
                background-color: #ebf8ff;
            }
            .today-label {
                background-color: #38a169;
                color: white;
                padding: 2px 8px;
                border-radius: 10px;
                font-size: 12px;
                margin-left: 10px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Doctor Dashboard</h1>
                <p>Welcome, Dr. """ + user_info.get('basic_info', {}).get('name', 'Doctor') + """</p>
            </div>
            <a href="/" class="back-button">← Back to Home</a>
            
            <div class="doctor-info">
                <h2 class="section-title">Personal Information</h2>
                <div class="info-grid">
    """
    
    # Add basic user info
    if 'basic_info' in user_info:
        basic = user_info['basic_info']
        for key, value in basic.items():
            if key != 'user_id':  # Skip user_id
                label = key.replace('_', ' ').title()
                html += f"""
                    <div class="info-item">
                        <div class="info-label">{label}</div>
                        <div>{value if value is not None else 'N/A'}</div>
                    </div>
                """
    
    # Add doctor-specific info
    if 'doctor_info' in user_info:
        doctor = user_info['doctor_info']
        for key, value in doctor.items():
            label = key.replace('_', ' ').title()
            html += f"""
                <div class="info-item">
                    <div class="info-label">{label}</div>
                    <div>{value if value is not None else 'N/A'}</div>
                </div>
            """
    
    # Add contact info
    if 'contact' in user_info:
        contact = user_info['contact']
        for key, value in contact.items():
            label = key.replace('_', ' ').title()
            html += f"""
                <div class="info-item">
                    <div class="info-label">{label}</div>
                    <div>{value if value is not None else 'N/A'}</div>
                </div>
            """
    
    # Close info grid and doctor info div
    html += """
                </div>
            </div>
            
            <div class="tab-container">
                <div class="tab active" onclick="openTab('weekly-tab')">Weekly Schedule</div>
                <div class="tab" onclick="openTab('appointments-tab')">All Appointments</div>
                <div class="tab" onclick="openTab('hospitals-tab')">Affiliated Hospitals</div>
                <div class="tab" onclick="openTab('stats-tab')">Statistics</div>
            </div>
            
            <div id="weekly-tab" class="tab-content">
                <h2 class="section-title">Upcoming Appointments (Next 7 Days)</h2>
    """
    
    # Add weekly appointments by day
    if appointments['weekly_by_day']:
        # Get today's day name for highlighting
        html += """
                <script>
                    const days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
                    const todayName = days[new Date().getDay()];
                    document.addEventListener('DOMContentLoaded', function() {
                        const todaySection = document.getElementById('day-' + todayName);
                        if (todaySection) {
                            todaySection.classList.add('highlight');
                        }
                    });
                </script>
        """
        
        for day_group in appointments['weekly_by_day']:
            day = day_group['day']
            day_appointments = day_group['appointments']
            
            # Check if this is today
            today_class = ""
            today_label = ""
            
            html += f"""
                <div id="day-{day}" class="day-container {today_class}">
                    <div class="day-header">
                        {day} {today_label}
                    </div>
                    <div class="day-body">
            """
            
            if day_appointments:
                for appt in day_appointments:
                    patient_age = appt.get('Patient_Age', 'N/A')
                    
                    html += f"""
                        <div class="weekly-appointment">
                            <div class="time-slot">{appt.get('Time', 'N/A')}</div>
                            <div class="patient-info">
                                <div><strong>{appt.get('Patient_Name', 'Unknown')}</strong> ({patient_age} yrs)</div>
                                <div>Hospital: {appt.get('Hospital_Name', 'N/A')}</div>
                                <div>Mode: {appt.get('Mode', 'In-person')} | Status: {appt.get('Status', 'N/A')}</div>
                            </div>
                            <div class="appointment-actions">
                                <a href="#" class="action-button">View Details</a>
                            </div>
                        </div>
                    """
            else:
                html += """
                        <p class="empty-message">No appointments scheduled.</p>
                """
            
            html += """
                    </div>
                </div>
            """
    else:
        html += """
                <p class="empty-message">No appointments scheduled for the next 7 days.</p>
        """
    
    # Close weekly tab and open appointments tab
    html += """
            </div>
            
            <div id="appointments-tab" class="tab-content" style="display: none;">
                <div class="sort-options">
                    <span>Sort appointments: </span>
                    <a href="?sort=earliest" class="sort-button """ + ('active' if sort_order == 'earliest' else '') + """">Earliest First</a>
                    <a href="?sort=farthest" class="sort-button """ + ('active' if sort_order == 'farthest' else '') + """">Latest First</a>
                </div>
                
                <div class="appointments">
                    <div class="appointment-section">
                        <h2 class="section-title">Upcoming Appointments</h2>
    """
    
    # Add upcoming appointments
    if appointments['upcoming']:
        for appt in appointments['upcoming']:
            html += f"""
                        <div class="appointment-card upcoming">
                            <div class="appointment-title">Appointment with {appt.get('Patient_Name', 'Unknown')}</div>
                            <div class="appointment-details"><strong>Date:</strong> {appt.get('Date')}</div>
                            <div class="appointment-details"><strong>Time:</strong> {appt.get('Time')}</div>
                            <div class="appointment-details"><strong>Hospital:</strong> {appt.get('Hospital_Name', 'N/A')}</div>
                            <div class="appointment-details"><strong>Mode:</strong> {appt.get('Mode', 'In-person')}</div>
                            <div class="appointment-details"><strong>Status:</strong> {appt.get('Status')}</div>
                        </div>
                """
    else:
        html += """
                        <p class="empty-message">No upcoming appointments.</p>
            """
    
    # Close upcoming section and open past section
    html += """
                    </div>
                    
                    <div class="appointment-section">
                        <h2 class="section-title">Past Appointments</h2>
    """
    
    # Add past appointments
    if appointments['past']:
        for appt in appointments['past']:
            html += f"""
                        <div class="appointment-card past">
                            <div class="appointment-title">Appointment with {appt.get('Patient_Name', 'Unknown')}</div>
                            <div class="appointment-details"><strong>Date:</strong> {appt.get('Date')}</div>
                            <div class="appointment-details"><strong>Time:</strong> {appt.get('Time')}</div>
                            <div class="appointment-details"><strong>Hospital:</strong> {appt.get('Hospital_Name', 'N/A')}</div>
                            <div class="appointment-details"><strong>Mode:</strong> {appt.get('Mode', 'In-person')}</div>
                            <div class="appointment-details"><strong>Status:</strong> {appt.get('Status')}</div>
                        </div>
                """
    else:
        html += """
                        <p class="empty-message">No past appointments.</p>
            """
    
    # Close appointments tab
    html += """
                    </div>
                </div>
            </div>
            
            <div id="hospitals-tab" class="tab-content" style="display: none;">
                <h2 class="section-title">Hospital Affiliations</h2>
    """
    
    # Add hospital affiliations
    if 'hospital_affiliations' in user_info and user_info['hospital_affiliations']:
        for affiliation in user_info['hospital_affiliations']:
            html += f"""
                <div class="hospital-affiliation">
                    <h3>{affiliation.get('hospital_name', 'Unknown Hospital')}</h3>
                    <p><strong>Date of Joining:</strong> {affiliation.get('date_of_joining', 'N/A')}</p>
                </div>
            """
    else:
        html += """
                <p class="empty-message">No hospital affiliations found.</p>
        """
    
    # Close hospitals tab and open stats tab
    html += """
            </div>
            
            <div id="stats-tab" class="tab-content" style="display: none;">
                <h2 class="section-title">Practice Statistics</h2>
                <div class="info-grid">
                    <div class="stat-item">
                        <div class="stat-label">Total Appointments</div>
                        <div class="stat-value">""" + str(doctor_stats['total_appointments']) + """</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-label">Completed Appointments</div>
                        <div class="stat-value">""" + str(doctor_stats['completed_appointments']) + """</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-label">Upcoming Appointments</div>
                        <div class="stat-value">""" + str(doctor_stats['upcoming_appointments']) + """</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-label">Affiliated Hospitals</div>
                        <div class="stat-value">""" + str(doctor_stats['affiliated_hospitals']) + """</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-label">Unique Patients</div>
                        <div class="stat-value">""" + str(doctor_stats.get('patient_count', 0)) + """</div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- No JavaScript needed for the simplified dashboard -->
    </body>
    </html>
    """
    
    return HttpResponse(html)

def hospital_dashboard(request, user_id):
    """View for hospital dashboard that displays all hospital information"""
    with connection.cursor() as cursor:
        # Fetch basic hospital information
        cursor.execute(
            """
            SELECT h.USER_ID, u.Name, h.Expertise, h.Number_Of_Beds_Available
            FROM HOSPITAL h
            JOIN USER u ON h.USER_ID = u.USER_ID
            WHERE h.USER_ID = %s
            """,
            [user_id]
        )
        hospital_info = cursor.fetchone()
        
        if not hospital_info:
            return HttpResponse("<h1>Error</h1><p>Invalid hospital ID or user is not a hospital.</p>")
        
        # Fetch affiliated doctors
        cursor.execute(
            """
            SELECT d.USER_ID, u.Name, d.Specialization, hda.Date_Of_Joining
            FROM DOCTOR d
            JOIN USER u ON d.USER_ID = u.USER_ID
            JOIN hospital_doctor_affiliation hda ON d.USER_ID = hda.Doctor_ID
            WHERE hda.Hospital_ID = %s
            ORDER BY u.Name
            """,
            [user_id]
        )
        doctors = dictfetchall(cursor)
        
        # Fetch appointment statistics
        cursor.execute(
            """
            SELECT 
                COUNT(*) as total_appointments,
                SUM(CASE WHEN a.Status = 'Confirmed' THEN 1 ELSE 0 END) as confirmed_appointments,
                SUM(CASE WHEN a.Status = 'Pending' THEN 1 ELSE 0 END) as pending_appointments,
                SUM(CASE WHEN a.Status = 'Completed' THEN 1 ELSE 0 END) as completed_appointments,
                SUM(CASE WHEN a.Status = 'Cancelled' THEN 1 ELSE 0 END) as cancelled_appointments
            FROM APPOINTMENTS a
            WHERE a.HOSPITAL_ID = %s
            """,
            [user_id]
        )
        appointment_stats = cursor.fetchone()
        
        # Fetch recent appointments
        cursor.execute(
            """
            SELECT 
                a.Appointment_ID,
                a.Date,
                a.Time,
                a.Mode,
                a.Status,
                p.USER_ID as Patient_ID,
                pu.Name as Patient_Name,
                d.USER_ID as Doctor_ID,
                du.Name as Doctor_Name,
                d.Specialization as Doctor_Specialization
            FROM APPOINTMENTS a
            JOIN PATIENT p ON a.PATIENT_ID = p.USER_ID
            JOIN USER pu ON p.USER_ID = pu.USER_ID
            JOIN DOCTOR d ON a.DOCTOR_ID = d.USER_ID
            JOIN USER du ON d.USER_ID = du.USER_ID
            WHERE a.HOSPITAL_ID = %s
            ORDER BY a.Date DESC, a.Time DESC
            LIMIT 10
            """,
            [user_id]
        )
        recent_appointments = dictfetchall(cursor)
        
        # Fetch department-wise patient footfall data
        cursor.execute(
            """
            SELECT 
                d.Specialization as Department,
                DATE_FORMAT(a.Date, '%%Y-%%m') as Month,
                COUNT(DISTINCT a.PATIENT_ID) as Patient_Count
            FROM APPOINTMENTS a
            JOIN DOCTOR d ON a.DOCTOR_ID = d.USER_ID
            WHERE a.HOSPITAL_ID = %s
            GROUP BY d.Specialization, DATE_FORMAT(a.Date, '%%Y-%%m')
            ORDER BY DATE_FORMAT(a.Date, '%%Y-%%m'), d.Specialization
            """,
            [user_id]
        )
        footfall_data = dictfetchall(cursor)
        
        # Organize footfall data by department and month for easy chart rendering
        departments = set()
        months = set()
        footfall_map = {}
        
        for item in footfall_data:
            department = item['Department']
            month = item['Month']
            count = item['Patient_Count']
            
            departments.add(department)
            months.add(month)
            
            if department not in footfall_map:
                footfall_map[department] = {}
            
            footfall_map[department][month] = count
        
        # Convert sets to sorted lists
        departments = sorted(list(departments))
        months = sorted(list(months))
        
        # Create dataset for chart
        datasets = []
        # Color palette for different departments
        colors = ['#4e73df', '#1cc88a', '#36b9cc', '#f6c23e', '#e74a3b', '#858796', '#5a5c69', '#2c9faf']
        
        for i, department in enumerate(departments):
            color_index = i % len(colors)
            data_points = []
            
            for month in months:
                data_points.append(footfall_map.get(department, {}).get(month, 0))
            
            datasets.append({
                'label': department,
                'data': data_points,
                'backgroundColor': colors[color_index],
                'borderColor': colors[color_index],
                'fill': False
            })
        
        # Get revenue data
        # Get revenue from approved claims
        cursor.execute(
            """
            SELECT 
                SUM(c.Amount_Covered) as total_claim_amount,
                COUNT(c.CLAIM_ID) as total_claims
            FROM claim c
            WHERE c.HOSPITAL_ID = %s AND c.Status = 'Approved'
            """,
            [user_id]
        )
        claim_revenue = dictfetchall(cursor)[0]
        
        # Get appointment counts (as a proxy for direct fees since we don't have fee data)
        # We'll assume a fixed fee of 500 for in-person appointments and 300 for telemedicine
        cursor.execute(
            """
            SELECT 
                COUNT(CASE WHEN a.Mode = 'In-Person' THEN 1 ELSE NULL END) as in_person_count,
                COUNT(CASE WHEN a.Mode = 'Telemedicine' THEN 1 ELSE NULL END) as telemedicine_count,
                COUNT(*) as total_appointments
            FROM APPOINTMENTS a
            WHERE a.HOSPITAL_ID = %s AND a.Status = 'Completed'
            """,
            [user_id]
        )
        appointment_counts = dictfetchall(cursor)[0]
        
        # Estimate direct appointment revenue
        in_person_fee = 500  # Fixed fee assumption
        telemedicine_fee = 300  # Fixed fee assumption
        in_person_revenue = appointment_counts.get('in_person_count', 0) * in_person_fee
        telemedicine_revenue = appointment_counts.get('telemedicine_count', 0) * telemedicine_fee
        direct_revenue = in_person_revenue + telemedicine_revenue
        
        # Get revenue by department (doctor specialization)
        cursor.execute(
            """
            SELECT 
                d.Specialization as department,
                COUNT(a.Appointment_ID) as appointment_count,
                SUM(CASE WHEN a.Mode = 'In-Person' THEN %s ELSE %s END) as estimated_revenue,
                COUNT(DISTINCT c.CLAIM_ID) as claim_count,
                COALESCE(SUM(c.Amount_Covered), 0) as claim_revenue
            FROM APPOINTMENTS a
            JOIN DOCTOR d ON a.DOCTOR_ID = d.USER_ID
            LEFT JOIN claim c ON a.HOSPITAL_ID = c.HOSPITAL_ID AND a.PATIENT_ID = c.PATIENT_ID AND c.Status = 'Approved'
            WHERE a.HOSPITAL_ID = %s AND a.Status = 'Completed'
            GROUP BY d.Specialization
            ORDER BY (COALESCE(SUM(c.Amount_Covered), 0) + SUM(CASE WHEN a.Mode = 'In-Person' THEN %s ELSE %s END)) DESC
            """,
            [in_person_fee, telemedicine_fee, user_id, in_person_fee, telemedicine_fee]
        )
        department_revenue = dictfetchall(cursor)
        
        # Calculate total revenue estimate
        total_estimated_revenue = float(claim_revenue.get('total_claim_amount', 0) or 0) + direct_revenue
        
        # Prepare chart data for revenue sources
        revenue_source_labels = ['Insurance Claims', 'Direct Payments']
        revenue_source_data = [float(claim_revenue.get('total_claim_amount', 0) or 0), float(direct_revenue)]
        revenue_source_colors = ['#4e73df', '#1cc88a']
        
        # Prepare chart data for department revenue
        dept_revenue_labels = [item['department'] for item in department_revenue]
        dept_revenue_data = [float(item['claim_revenue'] or 0) + float(item['estimated_revenue'] or 0) for item in department_revenue]
    
    # Generate HTML for the dashboard
    hospital_id, hospital_name, hospital_expertise, bed_count = hospital_info
    
    # Prepare JSON data for chart to reduce nesting in f-string
    months_json = json.dumps(months)
    datasets_json = json.dumps(datasets)
    revenue_source_labels_json = json.dumps(revenue_source_labels)
    revenue_source_data_json = json.dumps(revenue_source_data)
    revenue_source_colors_json = json.dumps(revenue_source_colors)
    dept_revenue_labels_json = json.dumps(dept_revenue_labels)
    dept_revenue_data_json = json.dumps(dept_revenue_data)
    
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Hospital Dashboard - {hospital_name}</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                margin: 0;
                padding: 0;
                background-color: #f5f5f5;
                color: #333;
            }}
            .container {{
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background-color: #2c5282;
                color: white;
                padding: 20px;
                text-align: center;
                border-radius: 5px 5px 0 0;
                margin-bottom: 20px;
            }}
            .card {{
                background-color: white;
                padding: 20px;
                border-radius: 5px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                margin-bottom: 20px;
            }}
            .card-title {{
                font-size: 1.5rem;
                margin-bottom: 15px;
                color: #2c5282;
                border-bottom: 1px solid #eee;
                padding-bottom: 10px;
            }}
            .info-grid {{
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 20px;
            }}
            .info-item {{
                padding: 15px;
                background-color: #f9f9f9;
                border-radius: 5px;
            }}
            .info-label {{
                font-weight: bold;
                margin-bottom: 5px;
            }}
            .info-value {{
                color: #2c5282;
                font-size: 1.2rem;
            }}
            .stats-container {{
                display: flex;
                justify-content: space-between;
                flex-wrap: wrap;
            }}
            .stat-box {{
                flex: 1;
                min-width: 150px;
                background-color: #f0f4f8;
                padding: 15px;
                margin: 10px;
                border-radius: 5px;
                text-align: center;
            }}
            .stat-value {{
                font-size: 2rem;
                font-weight: bold;
                color: #2c5282;
            }}
            .stat-label {{
                color: #64748b;
                margin-top: 5px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
            }}
            th, td {{
                padding: 12px 15px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }}
            th {{
                background-color: #f0f4f8;
                font-weight: bold;
                color: #2c5282;
            }}
            tr:hover {{
                background-color: #f9f9f9;
            }}
            .chart-container {{
                height: 400px;
                margin-top: 20px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>{hospital_name} Dashboard</h1>
                <p>Hospital ID: {hospital_id}</p>
                <div class="logout-container" style="position: absolute; top: 20px; right: 20px;">
                    <a href="javascript:void(0)" onclick="handleLogout()" class="logout-button" style="display: inline-block; background-color: #d15252; color: white; padding: 8px 15px; border-radius: 5px; text-decoration: none; font-weight: bold; transition: background-color 0.3s;" onmouseover="this.style.backgroundColor='#c23b3b'" onmouseout="this.style.backgroundColor='#d15252'">
                        <i style="margin-right: 5px;">⬅</i> Logout
                    </a>
                </div>
            </div>
            
            <div class="card">
                <h2 class="card-title">Hospital Information</h2>
                <div class="info-grid">
                    <div class="info-item">
                        <div class="info-label">Hospital Name</div>
                        <div class="info-value">{hospital_name}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Expertise</div>
                        <div class="info-value">{hospital_expertise}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Beds Available</div>
                        <div class="info-value">{bed_count}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Affiliated Doctors</div>
                        <div class="info-value">{len(doctors)}</div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2 class="card-title">Department-wise Patient Footfall</h2>
                <div class="chart-container">
                    <canvas id="footfallChart"></canvas>
                </div>
            </div>
            
            <div class="card">
                <h2 class="card-title">Hospital Revenue Breakdown</h2>
                <div class="info-grid">
                    <div class="info-item">
                        <div class="info-label">Total Estimated Revenue</div>
                        <div class="info-value">${"{:,.2f}".format(total_estimated_revenue)}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Insurance Claims Revenue</div>
                        <div class="info-value">${"{:,.2f}".format(float(claim_revenue.get('total_claim_amount', 0) or 0))}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Direct Payment Revenue</div>
                        <div class="info-value">${"{:,.2f}".format(direct_revenue)}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Total Appointments</div>
                        <div class="info-value">{appointment_counts.get('total_appointments', 0)}</div>
                    </div>
                </div>
                
                <div class="chart-grid">
                    <div class="chart-container" style="height: 300px; width: 45%; display: inline-block; margin-right: 5%;">
                        <canvas id="revenueSourceChart"></canvas>
                    </div>
                    <div class="chart-container" style="height: 300px; width: 45%; display: inline-block;">
                        <canvas id="departmentRevenueChart"></canvas>
                    </div>
                </div>
                
                <h3 style="margin-top: 20px; color: #2c5282;">Department Revenue Details</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Department</th>
                            <th>Appointments</th>
                            <th>Direct Revenue</th>
                            <th>Insurance Claims</th>
                            <th>Claim Revenue</th>
                            <th>Total Revenue</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"<tr><td>{item['department']}</td><td>{item['appointment_count']}</td><td>${float(item['estimated_revenue'] or 0):,.2f}</td><td>{item['claim_count'] or 0}</td><td>${float(item['claim_revenue'] or 0):,.2f}</td><td>${float(item['estimated_revenue'] or 0) + float(item['claim_revenue'] or 0):,.2f}</td></tr>" for item in department_revenue]) if department_revenue else "<tr><td colspan='6'>No revenue data found</td></tr>"}
                    </tbody>
                </table>
            </div>
            
            <div class="card">
                <h2 class="card-title">Appointment Statistics</h2>
                <div class="stats-container">
                    <div class="stat-box">
                        <div class="stat-value">{appointment_stats[0] if appointment_stats[0] else 0}</div>
                        <div class="stat-label">Total Appointments</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{appointment_stats[1] if appointment_stats[1] else 0}</div>
                        <div class="stat-label">Confirmed</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{appointment_stats[2] if appointment_stats[2] else 0}</div>
                        <div class="stat-label">Pending</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{appointment_stats[3] if appointment_stats[3] else 0}</div>
                        <div class="stat-label">Completed</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{appointment_stats[4] if appointment_stats[4] else 0}</div>
                        <div class="stat-label">Cancelled</div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2 class="card-title">Affiliated Doctors</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Doctor ID</th>
                            <th>Name</th>
                            <th>Specialization</th>
                            <th>Date of Joining</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"<tr><td>{doc['USER_ID']}</td><td>{doc['Name']}</td><td>{doc['Specialization']}</td><td>{doc['Date_Of_Joining']}</td></tr>" for doc in doctors]) if doctors else "<tr><td colspan='4'>No affiliated doctors found</td></tr>"}
                    </tbody>
                </table>
            </div>
            
            <div class="card">
                <h2 class="card-title">Recent Appointments</h2>
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Date</th>
                            <th>Time</th>
                            <th>Patient</th>
                            <th>Doctor</th>
                            <th>Mode</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"<tr><td>{app['Appointment_ID']}</td><td>{app['Date']}</td><td>{app['Time']}</td><td>{app['Patient_Name']} (ID: {app['Patient_ID']})</td><td>{app['Doctor_Name']} ({app['Doctor_Specialization']})</td><td>{app['Mode']}</td><td>{app['Status']}</td></tr>" for app in recent_appointments]) if recent_appointments else "<tr><td colspan='7'>No recent appointments found</td></tr>"}
                    </tbody>
                </table>
            </div>
        </div>
        
        <script>
            /* Handle logout */
            function handleLogout() {{
                /* Clear localStorage tokens */
                localStorage.removeItem('access_token');
                localStorage.removeItem('refresh_token');
                localStorage.removeItem('user_id');
                localStorage.removeItem('user_role');
                
                /* Call logout API */
                fetch('/api/auth/logout/', {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json'
                    }}
                }}).finally(() => {{
                    /* Redirect to home page */
                    window.location.href = '/';
                }});
            }}
            
            /* Initialize department-wise patient footfall chart */
            const ctx = document.getElementById('footfallChart').getContext('2d');
            
            const footfallChart = new Chart(ctx, {{
                type: 'line',
                data: {{
                    labels: {months_json},
                    datasets: {datasets_json}
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        title: {{
                            display: true,
                            text: 'Monthly Patient Footfall by Department',
                            font: {{
                                size: 16
                            }}
                        }},
                        legend: {{
                            position: 'top',
                        }}
                    }},
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            title: {{
                                display: true,
                                text: 'Number of Patients'
                            }},
                            ticks: {{
                                precision: 0
                            }}
                        }},
                        x: {{
                            title: {{
                                display: true,
                                text: 'Month'
                            }}
                        }}
                    }}
                }}
            }});
            
            /* Initialize revenue source pie chart */
            const revenueSourceCtx = document.getElementById('revenueSourceChart').getContext('2d');
            
            const revenueSourceChart = new Chart(revenueSourceCtx, {{
                type: 'pie',
                data: {{
                    labels: {revenue_source_labels_json},
                    datasets: [{{
                        data: {revenue_source_data_json},
                        backgroundColor: {revenue_source_colors_json},
                        hoverOffset: 4
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        title: {{
                            display: true,
                            text: 'Revenue Sources',
                            font: {{
                                size: 16
                            }}
                        }},
                        legend: {{
                            position: 'bottom',
                        }},
                        tooltip: {{
                            callbacks: {{
                                label: function(context) {{
                                    let label = context.label || '';
                                    if (label) {{
                                        label += ': ';
                                    }}
                                    if (context.parsed !== undefined) {{
                                        label += new Intl.NumberFormat('en-US', {{ style: 'currency', currency: 'USD' }}).format(context.parsed);
                                    }}
                                    return label;
                                }}
                            }}
                        }}
                    }}
                }}
            }});
            
            /* Initialize department revenue bar chart */
            const departmentRevenueCtx = document.getElementById('departmentRevenueChart').getContext('2d');
            
            const departmentRevenueChart = new Chart(departmentRevenueCtx, {{
                type: 'bar',
                data: {{
                    labels: {dept_revenue_labels_json},
                    datasets: [{{
                        label: 'Revenue by Department',
                        data: {dept_revenue_data_json},
                        backgroundColor: '#36b9cc',
                        borderColor: '#2c9faf',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        title: {{
                            display: true,
                            text: 'Revenue by Department',
                            font: {{
                                size: 16
                            }}
                        }},
                        legend: {{
                            display: false
                        }},
                        tooltip: {{
                            callbacks: {{
                                label: function(context) {{
                                    let label = context.dataset.label || '';
                                    if (label) {{
                                        label += ': ';
                                    }}
                                    if (context.parsed.y !== undefined) {{
                                        label += new Intl.NumberFormat('en-US', {{ style: 'currency', currency: 'USD' }}).format(context.parsed.y);
                                    }}
                                    return label;
                                }}
                            }}
                        }}
                    }},
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            title: {{
                                display: true,
                                text: 'Revenue (USD)'
                            }},
                            ticks: {{
                                callback: function(value, index, values) {{
                                    return '$' + value.toLocaleString();
                                }}
                            }}
                        }}
                    }}
                }}
            }});
        </script>
    </body>
    </html>
    """
    
    return HttpResponse(html)

def insurance_dashboard(request, user_id):
    """View for insurance provider dashboard"""
    # Get the active section from query parameters, default to 'overview'
    active_section = request.GET.get('section', 'overview')
    
    with connection.cursor() as cursor:
        # Fetch basic insurance provider information
        cursor.execute(
            """
            SELECT u.USER_ID, u.Name, u.Govt_ID, u.DOB, u.Gender
            FROM USER u
            JOIN INSURANCE_PROVIDER ip ON u.USER_ID = ip.USER_ID
            WHERE u.USER_ID = %s
            """,
            [user_id]
        )
        provider_info = cursor.fetchone()
        
        if not provider_info:
            return HttpResponse("<h1>Error</h1><p>Invalid insurance provider ID or user is not an insurance provider.</p>")
        
        # Extract provider information
        provider_id, provider_name, govt_id, dob, gender = provider_info
        
        # Format date
        if dob:
            dob_formatted = dob.strftime('%B %d, %Y')
        else:
            dob_formatted = 'Not provided'
        
        # Only fetch data for the active section to improve performance
        
        # Always fetch these for the overview
        # Fetch address information
        cursor.execute(
            """
            SELECT Street, City, State, Zip_Code
            FROM ADDRESS
            WHERE USER_ID = %s
            """,
            [user_id]
        )
        address = dictfetchall(cursor)
        
        # Fetch contact information
        cursor.execute(
            """
            SELECT Mobile, Email, Alternate_Mobile, Alternate_Email
            FROM CONTACT
            WHERE USER_ID = %s
            """,
            [user_id]
        )
        contact = dictfetchall(cursor)
        
        # Fetch policy information
        cursor.execute(
            """
            SELECT Policy_Number, Enrollment_Count
            FROM POLICY
            WHERE USER_ID = %s
            ORDER BY Policy_Number
            """,
            [user_id]
        )
        policies = dictfetchall(cursor)
        
        # Calculate total policy enrollment
        total_enrollment = sum(policy['Enrollment_Count'] for policy in policies)
        
        # Initialize variables with default values
        claim_stats = None
        recent_claims = None
        hospital_claims = None
        active_policies = None
        suspicious_claims = []  # Use empty lists instead of None
        high_value_claims = []  # Use empty lists instead of None
        
        # Fetch data based on active section
        if active_section in ['overview', 'claims']:
            # Fetch claim statistics
            cursor.execute(
                """
                SELECT
                    COUNT(*) as total_claims,
                    SUM(CASE WHEN Status = 'Approved' THEN 1 ELSE 0 END) as approved_claims,
                    SUM(CASE WHEN Status = 'Rejected' THEN 1 ELSE 0 END) as rejected_claims,
                    SUM(CASE WHEN Status = 'Pending' THEN 1 ELSE 0 END) as pending_claims,
                    AVG(Amount_Covered) as avg_claim_amount,
                    SUM(CASE WHEN Status = 'Approved' THEN Amount_Covered ELSE 0 END) as total_approved_amount
                FROM CLAIM
                WHERE INSURANCE_PROVIDER_ID = %s
                """,
                [user_id]
            )
            claim_stats = dictfetchall(cursor)[0]
            
            # Fetch claim details
            cursor.execute(
                """
                SELECT
                    c.CLAIM_ID,
                    c.PATIENT_ID,
                    pu.Name as patient_name,
                    c.HOSPITAL_ID,
                    hu.Name as hospital_name,
                    c.Policy_Number,
                    c.Status,
                    c.Claim_Date,
                    c.Amount_Covered
                FROM CLAIM c
                JOIN USER pu ON c.PATIENT_ID = pu.USER_ID
                JOIN USER hu ON c.HOSPITAL_ID = hu.USER_ID
                WHERE c.INSURANCE_PROVIDER_ID = %s
                ORDER BY c.Claim_Date DESC
                LIMIT 10
                """,
                [user_id]
            )
            recent_claims = dictfetchall(cursor)
            
        if active_section in ['overview', 'hospitals']:
            # Fetch hospitals with claims
            cursor.execute(
                """
                SELECT
                    c.HOSPITAL_ID,
                    hu.Name as hospital_name,
                    COUNT(*) as claim_count,
                    SUM(CASE WHEN c.Status = 'Approved' THEN c.Amount_Covered ELSE 0 END) as total_approved_amount
                FROM CLAIM c
                JOIN USER hu ON c.HOSPITAL_ID = hu.USER_ID
                WHERE c.INSURANCE_PROVIDER_ID = %s
                GROUP BY c.HOSPITAL_ID, hu.Name
                ORDER BY total_approved_amount DESC
                """,
                [user_id]
            )
            hospital_claims = dictfetchall(cursor)
            
        if active_section in ['overview', 'policies']:
            # Get active policies
            cursor.execute(
                """
                SELECT
                    ap.USER_ID as patient_id,
                    u.Name as patient_name,
                    p.Policy_Number,
                    COUNT(*) as policy_count
                FROM ACTIVE_POLICIES ap
                JOIN POLICY p ON ap.Policy_Number = p.Policy_Number
                JOIN USER u ON ap.USER_ID = u.USER_ID
                WHERE p.USER_ID = %s
                GROUP BY ap.USER_ID, u.Name, p.Policy_Number
                ORDER BY policy_count DESC
                LIMIT 10
                """,
                [user_id]
            )
            active_policies = dictfetchall(cursor)
            
        if active_section in ['overview', 'fraud']:
            # Get fraud detection data
            cursor.execute(
                """
                -- Patients with excessive claims in the past 3 months
                SELECT 
                    c.PATIENT_ID,
                    u.Name as patient_name,
                    COUNT(c.CLAIM_ID) as claim_count,
                    MIN(c.Claim_Date) as first_claim_date,
                    MAX(c.Claim_Date) as last_claim_date,
                    SUM(c.Amount_Covered) as total_claimed_amount
                FROM CLAIM c
                JOIN USER u ON c.PATIENT_ID = u.USER_ID
                WHERE 
                    c.INSURANCE_PROVIDER_ID = %s
                    AND c.Claim_Date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH)
                GROUP BY c.PATIENT_ID, u.Name
                HAVING COUNT(c.CLAIM_ID) >= 3
                ORDER BY claim_count DESC
                LIMIT 10
                """,
                [user_id]
            )
            suspicious_claims = dictfetchall(cursor)
            
            # Get high value claim patients
            cursor.execute(
                """
                -- Patients with high value claims (simplified by using fixed threshold)
                WITH PatientClaims AS (
                    SELECT 
                        c.PATIENT_ID,
                        u.Name as patient_name,
                        SUM(c.Amount_Covered) as total_amount,
                        COUNT(c.CLAIM_ID) as claim_count,
                        MIN(c.Claim_Date) as first_date,
                        MAX(c.Claim_Date) as last_date,
                        DATEDIFF(MAX(c.Claim_Date), MIN(c.Claim_Date)) as date_diff
                    FROM CLAIM c
                    JOIN USER u ON c.PATIENT_ID = u.USER_ID
                    WHERE 
                        c.INSURANCE_PROVIDER_ID = %s
                        AND c.Claim_Date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
                    GROUP BY c.PATIENT_ID, u.Name
                )
                SELECT *
                FROM PatientClaims
                -- Using simplified threshold of $8000
                WHERE total_amount > 8000 AND date_diff <= 90  -- 90 days = 3 months
                ORDER BY total_amount DESC
                LIMIT 10
                """,
                [user_id]
            )
            high_value_claims = dictfetchall(cursor)
        
    # Prepare fraud alert message for overview section
    fraud_alert = ""
    if active_section in ['overview', 'fraud'] and (suspicious_claims or high_value_claims):
        fraud_alert = f'<div class="fraud-alert">⚠️ There are {len(suspicious_claims)} patients with suspicious claim patterns and {len(high_value_claims)} patients with high value claims in a short period.</div>'
    
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Insurance Provider Dashboard - {provider_name}</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                margin: 0;
                padding: 0;
                background-color: #f5f5f5;
                color: #333;
            }}
            .container {{
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background-color: #4a6da7;
                color: white;
                padding: 20px;
                text-align: center;
                border-radius: 5px 5px 0 0;
                margin-bottom: 20px;
            }}
            .card {{
                background-color: white;
                padding: 20px;
                border-radius: 5px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                margin-bottom: 20px;
            }}
            .card-title {{
                font-size: 1.5rem;
                margin-bottom: 15px;
                color: #4a6da7;
                border-bottom: 1px solid #eee;
                padding-bottom: 10px;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }}
            .fraud-alert {{
                font-size: 1rem;
                background-color: #ffecec;
                border-left: 4px solid #f44336;
                padding: 10px 15px;
                margin-bottom: 20px;
            }}
            .info-grid {{
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 20px;
            }}
            .info-item {{
                padding: 15px;
                background-color: #f9f9f9;
                border-radius: 5px;
            }}
            .info-label {{
                font-weight: bold;
                margin-bottom: 5px;
                color: #666;
            }}
            .info-value {{
                color: #4a6da7;
                font-size: 1.2rem;
            }}
            .stats-container {{
                display: flex;
                justify-content: space-between;
                flex-wrap: wrap;
            }}
            .stat-box {{
                flex: 1;
                min-width: 150px;
                background-color: #f0f4f8;
                padding: 15px;
                margin: 10px;
                border-radius: 5px;
                text-align: center;
            }}
            .stat-value {{
                font-size: 2rem;
                font-weight: bold;
                color: #4a6da7;
            }}
            .stat-label {{
                color: #64748b;
                margin-top: 5px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
            }}
            th, td {{
                padding: 12px 15px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }}
            th {{
                background-color: #f0f4f8;
                font-weight: bold;
                color: #4a6da7;
            }}
            tr:hover {{
                background-color: #f9f9f9;
            }}
            .fraud-row {{
                background-color: #fff2f0;
            }}
            .status-approved {{
                color: green;
                font-weight: bold;
            }}
            .status-rejected {{
                color: red;
                font-weight: bold;
            }}
            .status-pending {{
                color: orange;
                font-weight: bold;
            }}
            .badge {{
                display: inline-block;
                padding: 3px 8px;
                border-radius: 12px;
                font-size: 0.8rem;
                font-weight: bold;
                color: white;
                background-color: #f44336;
            }}
            nav {{
                background-color: #4a6da7;
                padding: 10px;
                border-radius: 5px;
                margin-bottom: 20px;
            }}
            nav ul {{
                display: flex;
                list-style-type: none;
                margin: 0;
                padding: 0;
                justify-content: center;
            }}
            nav li {{
                margin: 0 10px;
            }}
            nav a {{
                color: white;
                text-decoration: none;
                padding: 8px 15px;
                border-radius: 5px;
                transition: background-color 0.3s;
            }}
            nav a:hover {{
                background-color: rgba(255, 255, 255, 0.2);
            }}
            nav a.active {{
                background-color: #4a6da7;
                color: white;
                font-weight: bold;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>{provider_name} Dashboard</h1>
                <p>Insurance Provider ID: {provider_id}</p>
                <div class="logout-container" style="position: absolute; top: 20px; right: 20px;">
                    <a href="/" class="logout-button" style="display: inline-block; background-color: #d15252; color: white; padding: 8px 15px; border-radius: 5px; text-decoration: none; font-weight: bold; transition: background-color 0.3s ease;">
                        <i style="margin-right: 5px;">⬅</i> Logout
                    </a>
                </div>
            </div>
            
            <nav>
                <ul>
                    <li><a href="?section=overview" class="{'' if active_section != 'overview' else 'active'}">Overview</a></li>
                    <li><a href="?section=profile" class="{'' if active_section != 'profile' else 'active'}">Profile</a></li>
                    <li><a href="?section=claims" class="{'' if active_section != 'claims' else 'active'}">Claims</a></li>
                    <li><a href="?section=policies" class="{'' if active_section != 'policies' else 'active'}">Policies</a></li>
                    <li><a href="?section=hospitals" class="{'' if active_section != 'hospitals' else 'active'}">Hospitals</a></li>
                    <li><a href="?section=fraud" class="{'' if active_section != 'fraud' else 'active'}">Fraud Detection</a></li>
                </ul>
            </nav>
            
            {f'''
            <div class="card">
                <h2 class="card-title">Provider Information</h2>
                <div class="info-grid">
                    <div class="info-item">
                        <div class="info-label">Provider Name</div>
                        <div class="info-value">{provider_name}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Government ID</div>
                        <div class="info-value">{govt_id}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Date of Establishment</div>
                        <div class="info-value">{dob_formatted}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Total Policy Enrollment</div>
                        <div class="info-value">{total_enrollment}</div>
                    </div>
                </div>
            </div>
            ''' if active_section in ['overview', 'profile'] else ''}
            
            {f'''
            <!-- Fraud Detection Summary Card (Overview) -->
            <div class="card">
                <h2 class="card-title">
                    Fraud & Anomaly Detection
                    <span class="badge">{len(suspicious_claims or []) + len(high_value_claims or [])} Alerts</span>
                </h2>
                
                {fraud_alert}
                
                <div>
                    <h3>Fraud Detection Summary</h3>
                    <div class="info-grid">
                        <div class="info-item">
                            <div class="info-label">Excessive Claims (Last 3 Months)</div>
                            <div class="info-value">{len(suspicious_claims or [])} Patients</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">High Value Claims</div>
                            <div class="info-value">{len(high_value_claims or [])} Patients</div>
                        </div>
                    </div>
                    
                    {f'''<p>For detailed information, <a href="?section=fraud">visit the fraud detection page</a>.</p>''' if suspicious_claims or high_value_claims else '<p>No fraud patterns detected in the system.</p>'}
                </div>
            </div>
            ''' if active_section == 'overview' and (suspicious_claims or high_value_claims) else ''}
            
            {f'''
            <div class="card">
                <h2 class="card-title">Contact Information</h2>
                <div class="info-grid">
                    <div class="info-item">
                        <div class="info-label">Street</div>
                        <div class="info-value">{address[0]['Street'] if address and 'Street' in address[0] else 'Not provided'}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">City</div>
                        <div class="info-value">{address[0]['City'] if address and 'City' in address[0] else 'Not provided'}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">State</div>
                        <div class="info-value">{address[0]['State'] if address and 'State' in address[0] else 'Not provided'}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Zip Code</div>
                        <div class="info-value">{address[0]['Zip_Code'] if address and 'Zip_Code' in address[0] else 'Not provided'}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Mobile</div>
                        <div class="info-value">{contact[0]['Mobile'] if contact and 'Mobile' in contact[0] else 'Not provided'}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Email</div>
                        <div class="info-value">{contact[0]['Email'] if contact and 'Email' in contact[0] else 'Not provided'}</div>
                    </div>
                </div>
            </div>
            ''' if active_section in ['profile'] else ''}
            
            {f'''
            <div class="card">
                <h2 class="card-title">Claim Statistics</h2>
                <div class="stats-container">
                    <div class="stat-box">
                        <div class="stat-value">{claim_stats['total_claims'] if claim_stats else 0}</div>
                        <div class="stat-label">Total Claims</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{claim_stats['approved_claims'] if claim_stats else 0}</div>
                        <div class="stat-label">Approved</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{claim_stats['rejected_claims'] if claim_stats else 0}</div>
                        <div class="stat-label">Rejected</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{claim_stats['pending_claims'] if claim_stats else 0}</div>
                        <div class="stat-label">Pending</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">${"{:,.2f}".format(float(claim_stats['avg_claim_amount'] or 0)) if claim_stats else "$0.00"}</div>
                        <div class="stat-label">Avg. Claim Amount</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">${"{:,.2f}".format(float(claim_stats['total_approved_amount'] or 0)) if claim_stats else "$0.00"}</div>
                        <div class="stat-label">Total Approved</div>
                    </div>
                </div>
            </div>
            ''' if active_section in ['overview', 'claims'] and claim_stats else ''}
            
            {f'''
            <div class="card">
                <h2 class="card-title">Policies Offered</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Policy Number</th>
                            <th>Current Enrollment</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"<tr><td>{policy['Policy_Number']}</td><td>{policy['Enrollment_Count']}</td></tr>" for policy in policies]) if policies else "<tr><td colspan='2'>No policies found</td></tr>"}
                    </tbody>
                </table>
            </div>
            ''' if active_section in ['overview', 'policies'] and policies else ''}
            
            {f'''
            <div class="card">
                <h2 class="card-title">Recent Claims</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Claim ID</th>
                            <th>Patient</th>
                            <th>Hospital</th>
                            <th>Policy Number</th>
                            <th>Date</th>
                            <th>Amount</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"""<tr class="{'fraud-row' if any(patient['PATIENT_ID'] == claim['PATIENT_ID'] for patient in suspicious_claims + high_value_claims) else ''}">
                            <td>{claim['CLAIM_ID']}</td>
                            <td>{claim['patient_name']} (ID: {claim['PATIENT_ID']})</td>
                            <td>{claim['hospital_name']} (ID: {claim['HOSPITAL_ID']})</td>
                            <td>{claim['Policy_Number']}</td>
                            <td>{claim['Claim_Date'].strftime('%Y-%m-%d')}</td>
                            <td>${float(claim['Amount_Covered']):,.2f}</td>
                            <td class="status-{claim['Status'].lower()}">{claim['Status']}</td>
                        </tr>""" for claim in recent_claims]) if recent_claims else "<tr><td colspan='7'>No recent claims found</td></tr>"}
                    </tbody>
                </table>
            </div>
            ''' if active_section in ['overview', 'claims'] and recent_claims else ''}
            
            {f'''
            <div class="card">
                <h2 class="card-title">Hospital Claims</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Hospital ID</th>
                            <th>Hospital Name</th>
                            <th>Total Claims</th>
                            <th>Total Approved Amount</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"""<tr>
                            <td>{hosp['HOSPITAL_ID']}</td>
                            <td>{hosp['hospital_name']}</td>
                            <td>{hosp['claim_count']}</td>
                            <td>${float(hosp['total_approved_amount'] or 0):,.2f}</td>
                        </tr>""" for hosp in hospital_claims]) if hospital_claims else "<tr><td colspan='4'>No hospital claims found</td></tr>"}
                    </tbody>
                </table>
            </div>
            ''' if active_section in ['overview', 'hospitals'] and hospital_claims else ''}
            
            {f'''
            <div class="card">
                <h2 class="card-title">Patients with Active Policies</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Patient ID</th>
                            <th>Patient Name</th>
                            <th>Policy Number</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"""<tr class="{'fraud-row' if any(patient['PATIENT_ID'] == policy['patient_id'] for patient in suspicious_claims + high_value_claims) else ''}">
                            <td>{policy['patient_id']}</td>
                            <td>{policy['patient_name']}</td>
                            <td>{policy['Policy_Number']}</td>
                        </tr>""" for policy in active_policies]) if active_policies else "<tr><td colspan='3'>No active policies found</td></tr>"}
                    </tbody>
                </table>
            </div>
            ''' if active_section in ['overview', 'policies'] and active_policies else ''}
            
            {f'''
            <div class="card">
                <h2 class="card-title">
                    Fraud & Anomaly Detection
                    <span class="badge">{len(suspicious_claims or []) + len(high_value_claims or [])} Alerts</span>
                </h2>
                
                {fraud_alert}
                
                <h3>Patients with Excessive Claims (Last 3 Months)</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Patient ID</th>
                            <th>Patient Name</th>
                            <th>Claim Count</th>
                            <th>First Claim</th>
                            <th>Last Claim</th>
                            <th>Total Amount</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"""<tr class="fraud-row">
                            <td>{patient['PATIENT_ID']}</td>
                            <td>{patient['patient_name']}</td>
                            <td>{patient['claim_count']}</td>
                            <td>{patient['first_claim_date'].strftime('%Y-%m-%d') if patient['first_claim_date'] else 'N/A'}</td>
                            <td>{patient['last_claim_date'].strftime('%Y-%m-%d') if patient['last_claim_date'] else 'N/A'}</td>
                            <td>${float(patient['total_claimed_amount']):,.2f}</td>
                        </tr>""" for patient in suspicious_claims]) if suspicious_claims else "<tr><td colspan='6'>No suspicious claim patterns detected</td></tr>"}
                    </tbody>
                </table>
                
                <h3>Patients with High Value Claims in Short Period</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Patient ID</th>
                            <th>Patient Name</th>
                            <th>Total Amount</th>
                            <th>Claim Count</th>
                            <th>First Claim</th>
                            <th>Last Claim</th>
                            <th>Days Between</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"""<tr class="fraud-row">
                            <td>{patient['PATIENT_ID']}</td>
                            <td>{patient['patient_name']}</td>
                            <td>${float(patient['total_amount']):,.2f}</td>
                            <td>{patient['claim_count']}</td>
                            <td>{patient['first_date'].strftime('%Y-%m-%d') if patient['first_date'] else 'N/A'}</td>
                            <td>{patient['last_date'].strftime('%Y-%m-%d') if patient['last_date'] else 'N/A'}</td>
                            <td>{patient['date_diff']}</td>
                        </tr>""" for patient in high_value_claims]) if high_value_claims else "<tr><td colspan='7'>No high value claim patterns detected</td></tr>"}
                    </tbody>
                </table>
            </div>
            ''' if active_section == 'fraud' else ''}
        </div>
    </body>
    </html>
    """
    
    return HttpResponse(html)

def hospital_patient_footfall_api(request, hospital_id):
    """API to get department-wise patient footfall data for a hospital"""
    try:
        with connection.cursor() as cursor:
            # Verify that the hospital exists
            cursor.execute(
                """
                SELECT h.USER_ID
                FROM HOSPITAL h
                WHERE h.USER_ID = %s
                """,
                [hospital_id]
            )
            hospital = cursor.fetchone()
            
            if not hospital:
                return JsonResponse({'error': 'Hospital not found'}, status=404)
            
            # Fetch department-wise patient footfall data
            cursor.execute(
                """
                SELECT 
                    d.Specialization as Department,
                    DATE_FORMAT(a.Date, '%%Y-%%m') as Month,
                    COUNT(DISTINCT a.PATIENT_ID) as Patient_Count
                FROM APPOINTMENTS a
                JOIN DOCTOR d ON a.DOCTOR_ID = d.USER_ID
                WHERE a.HOSPITAL_ID = %s
                GROUP BY d.Specialization, DATE_FORMAT(a.Date, '%%Y-%%m')
                ORDER BY DATE_FORMAT(a.Date, '%%Y-%%m'), d.Specialization
                """,
                [hospital_id]
            )
            footfall_data = dictfetchall(cursor)
            
            # Organize footfall data by department and month
            departments = set()
            months = set()
            footfall_map = {}
            
            for item in footfall_data:
                department = item['Department']
                month = item['Month']
                count = item['Patient_Count']
                
                departments.add(department)
                months.add(month)
                
                if department not in footfall_map:
                    footfall_map[department] = {}
                
                footfall_map[department][month] = count
            
            # Convert sets to sorted lists
            departments = sorted(list(departments))
            months = sorted(list(months))
            
            # Prepare chart data format
            chart_data = {
                'labels': months,
                'departments': departments,
                'datasets': []
            }
            
            # Color palette for different departments
            colors = ['#4e73df', '#1cc88a', '#36b9cc', '#f6c23e', '#e74a3b', '#858796', '#5a5c69', '#2c9faf']
            
            for i, department in enumerate(departments):
                color_index = i % len(colors)
                data_points = []
                
                for month in months:
                    data_points.append(footfall_map.get(department, {}).get(month, 0))
                
                chart_data['datasets'].append({
                    'label': department,
                    'data': data_points,
                    'backgroundColor': colors[color_index],
                    'borderColor': colors[color_index],
                    'fill': False
                })
            
            # Also include raw data for alternative visualizations
            raw_data = []
            for department in departments:
                for month in months:
                    count = footfall_map.get(department, {}).get(month, 0)
                    if count > 0:  # Only include non-zero entries
                        raw_data.append({
                            'department': department,
                            'month': month,
                            'count': count
                        })
            
            return JsonResponse({
                'chart_data': chart_data,
                'raw_data': raw_data
            })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def hospital_revenue_api(request, hospital_id):
    """API to get revenue breakdown for a hospital"""
    try:
        with connection.cursor() as cursor:
            # Verify that the hospital exists
            cursor.execute(
                """
                SELECT h.USER_ID
                FROM HOSPITAL h
                WHERE h.USER_ID = %s
                """,
                [hospital_id]
            )
            hospital = cursor.fetchone()
            
            if not hospital:
                return JsonResponse({'error': 'Hospital not found'}, status=404)
            
            # Get revenue from approved claims
            cursor.execute(
                """
                SELECT 
                    SUM(c.Amount_Covered) as total_claim_amount,
                    COUNT(c.CLAIM_ID) as total_claims
                FROM claim c
                WHERE c.HOSPITAL_ID = %s AND c.Status = 'Approved'
                """,
                [hospital_id]
            )
            claim_revenue = dictfetchall(cursor)[0]
            
            # Get revenue breakdown by month
            cursor.execute(
                """
                SELECT 
                    DATE_FORMAT(c.Claim_Date, '%%Y-%%m') as month,
                    SUM(c.Amount_Covered) as monthly_revenue,
                    COUNT(c.CLAIM_ID) as claim_count
                FROM claim c
                WHERE c.HOSPITAL_ID = %s AND c.Status = 'Approved'
                GROUP BY DATE_FORMAT(c.Claim_Date, '%%Y-%%m')
                ORDER BY month
                """,
                [hospital_id]
            )
            monthly_revenue = dictfetchall(cursor)
            
            # Get revenue breakdown by insurance provider
            cursor.execute(
                """
                SELECT 
                    ip.USER_ID as provider_id,
                    u.Name as provider_name,
                    SUM(c.Amount_Covered) as provider_revenue,
                    COUNT(c.CLAIM_ID) as claim_count
                FROM claim c
                JOIN USER u ON c.INSURANCE_PROVIDER_ID = u.USER_ID
                JOIN INSURANCE_PROVIDER ip ON c.INSURANCE_PROVIDER_ID = ip.USER_ID
                WHERE c.HOSPITAL_ID = %s AND c.Status = 'Approved'
                GROUP BY ip.USER_ID, u.Name
                ORDER BY provider_revenue DESC
                """,
                [hospital_id]
            )
            provider_revenue = dictfetchall(cursor)
            
            # Get appointment counts (as a proxy for direct fees since we don't have fee data)
            # We'll assume a fixed fee of 500 for in-person appointments and 300 for telemedicine
            cursor.execute(
                """
                SELECT 
                    COUNT(CASE WHEN a.Mode = 'In-Person' THEN 1 ELSE NULL END) as in_person_count,
                    COUNT(CASE WHEN a.Mode = 'Telemedicine' THEN 1 ELSE NULL END) as telemedicine_count,
                    COUNT(*) as total_appointments
                FROM APPOINTMENTS a
                WHERE a.HOSPITAL_ID = %s AND a.Status = 'Completed'
                """,
                [hospital_id]
            )
            appointment_counts = dictfetchall(cursor)[0]
            
            # Estimate direct appointment revenue
            in_person_fee = 500  # Fixed fee assumption
            telemedicine_fee = 300  # Fixed fee assumption
            in_person_revenue = appointment_counts['in_person_count'] * in_person_fee
            telemedicine_revenue = appointment_counts['telemedicine_count'] * telemedicine_fee
            direct_revenue = in_person_revenue + telemedicine_revenue
            
            # Get revenue by department (doctor specialization)
            cursor.execute(
                """
                SELECT 
                    d.Specialization as department,
                    COUNT(a.Appointment_ID) as appointment_count,
                    SUM(CASE WHEN a.Mode = 'In-Person' THEN %s ELSE %s END) as estimated_revenue,
                    COUNT(DISTINCT c.CLAIM_ID) as claim_count,
                    COALESCE(SUM(c.Amount_Covered), 0) as claim_revenue
                FROM APPOINTMENTS a
                JOIN DOCTOR d ON a.DOCTOR_ID = d.USER_ID
                LEFT JOIN claim c ON a.HOSPITAL_ID = c.HOSPITAL_ID AND a.PATIENT_ID = c.PATIENT_ID AND c.Status = 'Approved'
                WHERE a.HOSPITAL_ID = %s AND a.Status = 'Completed'
                GROUP BY d.Specialization
                ORDER BY (COALESCE(SUM(c.Amount_Covered), 0) + SUM(CASE WHEN a.Mode = 'In-Person' THEN %s ELSE %s END)) DESC
                """,
                [in_person_fee, telemedicine_fee, hospital_id, in_person_fee, telemedicine_fee]
            )
            department_revenue = dictfetchall(cursor)
            
            # Calculate total revenue estimate
            total_estimated_revenue = (claim_revenue['total_claim_amount'] or 0) + direct_revenue
            
            # Prepare chart data for monthly revenue
            months = [item['month'] for item in monthly_revenue]
            monthly_amounts = [float(item['monthly_revenue'] or 0) for item in monthly_revenue]
            
            # Prepare chart data for department revenue
            departments = [item['department'] for item in department_revenue]
            department_amounts = [float(item['claim_revenue'] or 0) + float(item['estimated_revenue'] or 0) for item in department_revenue]
            
            # Prepare chart data for revenue sources
            sources = ['Insurance Claims', 'Direct Payments']
            source_amounts = [float(claim_revenue['total_claim_amount'] or 0), float(direct_revenue)]
            
            return JsonResponse({
                'summary': {
                    'total_estimated_revenue': float(total_estimated_revenue),
                    'claim_revenue': float(claim_revenue['total_claim_amount'] or 0),
                    'direct_revenue': float(direct_revenue),
                    'total_claims': claim_revenue['total_claims'],
                    'total_appointments': appointment_counts['total_appointments'],
                    'in_person_appointments': appointment_counts['in_person_count'],
                    'telemedicine_appointments': appointment_counts['telemedicine_count']
                },
                'monthly_revenue': {
                    'labels': months,
                    'data': monthly_amounts
                },
                'department_revenue': {
                    'labels': departments,
                    'data': department_amounts
                },
                'revenue_sources': {
                    'labels': sources,
                    'data': source_amounts
                },
                'provider_revenue': provider_revenue,
                'department_details': department_revenue
            })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def insurance_fraud_detection_api(request, provider_id):
    """API to detect fraudulent or anomalous claim patterns for an insurance provider"""
    try:
        # Default thresholds
        claim_count_threshold = 3  # Number of claims
        time_period_months = 3     # Time period in months
        policy_percentage_threshold = 80  # % of policy amount
        
        # Override defaults with query parameters if provided
        if 'claim_threshold' in request.GET:
            claim_count_threshold = int(request.GET.get('claim_threshold'))
        if 'months' in request.GET:
            time_period_months = int(request.GET.get('months'))
        if 'policy_percentage' in request.GET:
            policy_percentage_threshold = int(request.GET.get('policy_percentage'))
            
        with connection.cursor() as cursor:
            # Verify that the provider exists
            cursor.execute(
                """
                SELECT ip.USER_ID
                FROM INSURANCE_PROVIDER ip
                WHERE ip.USER_ID = %s
                """,
                [provider_id]
            )
            provider = cursor.fetchone()
            
            if not provider:
                return JsonResponse({'error': 'Insurance provider not found'}, status=404)
            
            # Get patients with excessive claim counts in the given time period
            cursor.execute(
                """
                SELECT 
                    c.PATIENT_ID,
                    u.Name as patient_name,
                    COUNT(c.CLAIM_ID) as claim_count,
                    MIN(c.Claim_Date) as first_claim_date,
                    MAX(c.Claim_Date) as last_claim_date,
                    SUM(c.Amount_Covered) as total_claimed_amount
                FROM CLAIM c
                JOIN USER u ON c.PATIENT_ID = u.USER_ID
                WHERE 
                    c.INSURANCE_PROVIDER_ID = %s
                    AND c.Claim_Date >= DATE_SUB(CURDATE(), INTERVAL %s MONTH)
                GROUP BY c.PATIENT_ID, u.Name
                HAVING COUNT(c.CLAIM_ID) >= %s
                ORDER BY claim_count DESC
                """,
                [provider_id, time_period_months, claim_count_threshold]
            )
            excessive_claims = dictfetchall(cursor)
            
            # Get patients who claimed high percentage of their policy amount in a short time
            cursor.execute(
                """
                WITH PatientPolicies AS (
                    SELECT 
                        ap.USER_ID as patient_id,
                        p.Policy_Number,
                        p.USER_ID as provider_id
                    FROM ACTIVE_POLICIES ap
                    JOIN POLICY p ON ap.Policy_Number = p.Policy_Number
                    WHERE p.USER_ID = %s
                ),
                PatientPolicyDetails AS (
                    SELECT 
                        pp.patient_id,
                        u.Name as patient_name,
                        GROUP_CONCAT(DISTINCT pp.Policy_Number) as policies,
                        SUM(c.Amount_Covered) as claimed_amount,
                        COUNT(c.CLAIM_ID) as claim_count,
                        MIN(c.Claim_Date) as first_claim_date,
                        MAX(c.Claim_Date) as last_claim_date
                    FROM PatientPolicies pp
                    JOIN USER u ON pp.patient_id = u.USER_ID
                    JOIN CLAIM c ON pp.patient_id = c.PATIENT_ID 
                    AND c.INSURANCE_PROVIDER_ID = pp.provider_id
                    WHERE c.Claim_Date >= DATE_SUB(CURDATE(), INTERVAL %s MONTH)
                    GROUP BY pp.patient_id, u.Name
                )
                SELECT *
                FROM PatientPolicyDetails
                WHERE claimed_amount > (
                    -- This is a simplification. We're assuming a fixed policy value of 10000
                    -- In a real system, you would join with the actual policy value
                    10000 * %s / 100
                )
                ORDER BY claimed_amount DESC
                """,
                [provider_id, time_period_months, policy_percentage_threshold]
            )
            high_percentage_claims = dictfetchall(cursor)
            
            # Get combined list of anomalies with minimal duplication
            anomalies = []
            seen_patients = set()
            
            # Process excessive claims
            for patient in excessive_claims:
                patient_id = patient['PATIENT_ID']
                seen_patients.add(patient_id)
                
                anomalies.append({
                    'patient_id': patient_id,
                    'patient_name': patient['patient_name'],
                    'claim_count': patient['claim_count'],
                    'first_claim_date': patient['first_claim_date'].strftime('%Y-%m-%d') if patient['first_claim_date'] else None,
                    'last_claim_date': patient['last_claim_date'].strftime('%Y-%m-%d') if patient['last_claim_date'] else None,
                    'total_claimed_amount': float(patient['total_claimed_amount']) if patient['total_claimed_amount'] else 0,
                    'anomaly_type': 'excessive_claims',
                    'anomaly_description': f"Filed {patient['claim_count']} claims in {time_period_months} months"
                })
            
            # Process high percentage claims
            for patient in high_percentage_claims:
                patient_id = patient['patient_id']
                if patient_id in seen_patients:
                    # Update existing entry with additional anomaly info
                    for anomaly in anomalies:
                        if anomaly['patient_id'] == patient_id:
                            anomaly['anomaly_type'] += ',high_percentage'
                            anomaly['anomaly_description'] += f"; Claimed ${float(patient['claimed_amount']):,.2f} (over {policy_percentage_threshold}% threshold)"
                            break
                else:
                    seen_patients.add(patient_id)
                    anomalies.append({
                        'patient_id': patient_id,
                        'patient_name': patient['patient_name'],
                        'claim_count': patient['claim_count'],
                        'first_claim_date': patient['first_claim_date'].strftime('%Y-%m-%d') if patient['first_claim_date'] else None,
                        'last_claim_date': patient['last_claim_date'].strftime('%Y-%m-%d') if patient['last_claim_date'] else None,
                        'total_claimed_amount': float(patient['claimed_amount']) if patient['claimed_amount'] else 0,
                        'policies': patient['policies'],
                        'anomaly_type': 'high_percentage',
                        'anomaly_description': f"Claimed ${float(patient['claimed_amount']):,.2f} (over {policy_percentage_threshold}% threshold) in {time_period_months} months"
                    })
            
            # Get detailed claim history for the anomalous patients
            patient_ids = list(seen_patients)
            
            if patient_ids:
                cursor.execute(
                    """
                    SELECT 
                        c.CLAIM_ID,
                        c.PATIENT_ID,
                        u.Name as patient_name,
                        c.Policy_Number,
                        c.Claim_Date,
                        c.Status,
                        c.Amount_Covered,
                        h.USER_ID as hospital_id,
                        hu.Name as hospital_name
                    FROM CLAIM c
                    JOIN USER u ON c.PATIENT_ID = u.USER_ID
                    JOIN USER hu ON c.HOSPITAL_ID = hu.USER_ID
                    JOIN HOSPITAL h ON c.HOSPITAL_ID = h.USER_ID
                    WHERE 
                        c.PATIENT_ID IN ({','.join(['%s'] * len(patient_ids))})
                        AND c.INSURANCE_PROVIDER_ID = %s
                    ORDER BY c.PATIENT_ID, c.Claim_Date DESC
                    """,
                    patient_ids + [provider_id]
                )
                detailed_claims = dictfetchall(cursor)
                
                # Organize claims by patient
                claims_by_patient = {}
                for claim in detailed_claims:
                    patient_id = claim['PATIENT_ID']
                    if patient_id not in claims_by_patient:
                        claims_by_patient[patient_id] = []
                    
                    claims_by_patient[patient_id].append({
                        'claim_id': claim['CLAIM_ID'],
                        'policy_number': claim['Policy_Number'],
                        'claim_date': claim['Claim_Date'].strftime('%Y-%m-%d'),
                        'status': claim['Status'],
                        'amount': float(claim['Amount_Covered']),
                        'hospital_id': claim['hospital_id'],
                        'hospital_name': claim['hospital_name']
                    })
            else:
                claims_by_patient = {}
            
            # Prepare summary statistics
            num_excessive_claims = len(excessive_claims)
            num_high_percentage = len(high_percentage_claims)
            total_anomalous_patients = len(anomalies)
            
            return JsonResponse({
                'summary': {
                    'total_anomalous_patients': total_anomalous_patients,
                    'excessive_claims_patients': num_excessive_claims,
                    'high_percentage_patients': num_high_percentage,
                    'thresholds': {
                        'claim_count': claim_count_threshold,
                        'time_period_months': time_period_months,
                        'policy_percentage': policy_percentage_threshold
                    }
                },
                'anomalies': anomalies,
                'claims_by_patient': claims_by_patient
            })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def book_appointment_form(request, user_id):
    """View for displaying the appointment booking form"""
    # Verify that the user exists and is a patient
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT u.USER_ID, u.Name, u.Role
            FROM USER u
            WHERE u.USER_ID = %s AND u.Role = 'Patient'
            """,
            [user_id]
        )
        patient = cursor.fetchone()
        
        if not patient:
            return HttpResponse("<h1>Error</h1><p>Invalid patient ID or user is not a patient.</p>")
        
        # Get all doctors
        cursor.execute(
            """
            SELECT d.USER_ID, u.Name, d.Specialization
            FROM DOCTOR d
            JOIN USER u ON d.USER_ID = u.USER_ID
            ORDER BY u.Name
            """
        )
        doctors = dictfetchall(cursor)
        
        # Get all hospitals
        cursor.execute(
            """
            SELECT h.USER_ID, u.Name, h.Expertise
            FROM HOSPITAL h
            JOIN USER u ON h.USER_ID = u.USER_ID
            ORDER BY u.Name
            """
        )
        hospitals = dictfetchall(cursor)
    
    # Generate HTML for the form
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Book Appointment</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                line-height: 1.6;
                margin: 0;
                padding: 0;
                background-color: #f5f5f5;
                color: #333;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
            }
            .header {
                background-color: #2c5282;
                color: white;
                padding: 20px;
                text-align: center;
                border-radius: 5px 5px 0 0;
            }
            .form-container {
                background-color: white;
                padding: 20px;
                border-radius: 0 0 5px 5px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
            }
            .form-group {
                margin-bottom: 20px;
            }
            label {
                display: block;
                margin-bottom: 5px;
                font-weight: bold;
            }
            input, select {
                width: 100%;
                padding: 10px;
                border: 1px solid #ddd;
                border-radius: 5px;
                font-size: 16px;
            }
            .button {
                background-color: #2c5282;
                color: white;
                border: none;
                padding: 12px 20px;
                cursor: pointer;
                border-radius: 5px;
                font-size: 16px;
                width: 100%;
            }
            .button:hover {
                background-color: #1a365d;
            }
            .back-link {
                display: inline-block;
                margin-bottom: 20px;
                color: #2c5282;
                text-decoration: none;
            }
            .back-link:hover {
                text-decoration: underline;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <a href="/patient/dashboard/""" + str(user_id) + """/" class="back-link">← Back to Dashboard</a>
            <div class="header">
                <h1>Book New Appointment</h1>
            </div>
            <div class="form-container">
                <form id="appointmentForm" action="/patient/book-appointment/submit/""" + str(user_id) + """/" method="post">
                    <input type="hidden" name="patient_id" value=" """ + str(user_id) + """ ">
                    
                    <div class="form-group">
                        <label for="doctor">Select Doctor:</label>
                        <select id="doctor" name="doctor_id" required>
                            <option value="">-- Select a Doctor --</option>
    """
    
    # Add doctors to the dropdown
    for doctor in doctors:
        html += f"""<option value="{doctor['USER_ID']}">{doctor['Name']} - {doctor['Specialization']}</option>"""
    
    html += """
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label for="hospital">Select Hospital:</label>
                        <select id="hospital" name="hospital_id" required>
                            <option value="">-- Select a Hospital --</option>
    """
    
    # Add hospitals to the dropdown
    for hospital in hospitals:
        html += f"""<option value="{hospital['USER_ID']}">{hospital['Name']}</option>"""
    
    html += """
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label for="date">Appointment Date:</label>
                        <input type="date" id="date" name="date" required min="" >
                    </div>
                    
                    <div class="form-group">
                        <label for="time">Appointment Time:</label>
                        <input type="time" id="time" name="time" required>
                    </div>
                    
                    <div class="form-group">
                        <label for="mode">Mode of Appointment:</label>
                        <select id="mode" name="mode" required>
                            <option value="">-- Select Mode --</option>
                            <option value="In-Person">In-Person</option>
                            <option value="Telemedicine">Telemedicine</option>
                        </select>
                    </div>
                    
                    <button type="submit" class="button">Book Appointment</button>
                </form>
            </div>
        </div>
        
        <script>
            // Set minimum date to today
            document.addEventListener('DOMContentLoaded', function() {
                const today = new Date().toISOString().split('T')[0];
                document.getElementById('date').min = today;
            });
        </script>
    </body>
    </html>
    """
    
    return HttpResponse(html)

def submit_appointment(request, user_id):
    """Process the appointment booking form submission"""
    if request.method != 'POST':
        return HttpResponse("<h1>Error</h1><p>Invalid request method.</p>")
    
    try:
        # Get form data
        doctor_id = request.POST.get('doctor_id')
        hospital_id = request.POST.get('hospital_id')
        appointment_date = request.POST.get('date')
        appointment_time = request.POST.get('time')
        mode = request.POST.get('mode')
        
        # Validate input
        if not all([doctor_id, hospital_id, appointment_date, appointment_time, mode]):
            return HttpResponse("<h1>Error</h1><p>All fields are required.</p>")
        
        # Insert new appointment
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO APPOINTMENTS 
                (DOCTOR_ID, HOSPITAL_ID, PATIENT_ID, Date, Time, Mode, Status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                [doctor_id, hospital_id, user_id, appointment_date, appointment_time, mode, 'Scheduled']
            )
            connection.commit()
        
        # Redirect to dashboard with a success parameter
        return redirect(f'/patient/dashboard/{user_id}/?booking_success=true')
    
    except Exception as e:
        return HttpResponse(f"<h1>Error</h1><p>An error occurred while booking the appointment: {str(e)}</p>") 

def write_prescription(request, doctor_id, appointment_id):
    """View for doctor to write prescription for a patient"""
    if request.method == 'POST':
        # Handle form submission
        patient_id = request.POST.get('patient_id')
        symptoms = request.POST.get('symptoms')
        diagnosis = request.POST.get('diagnosis')
        medication = request.POST.get('medication')
        instructions = request.POST.get('instructions')
        follow_up = request.POST.get('follow_up')
        
        # Generate a unique document ID (simple approach)
        import random
        document_id = random.randint(10000, 99999)
        
        # Create file path
        import os
        prescription_dir = 'prescriptions'
        os.makedirs(prescription_dir, exist_ok=True)
        file_path = f"{prescription_dir}/prescription_{doctor_id}_{patient_id}_{document_id}.txt"
        
        # Write prescription to file
        with open(file_path, 'w') as f:
            f.write(f"PRESCRIPTION #{document_id}\n")
            f.write(f"Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
            f.write(f"Doctor ID: {doctor_id}\n")
            f.write(f"Patient ID: {patient_id}\n")
            f.write(f"Appointment ID: {appointment_id}\n\n")
            f.write(f"Symptoms: {symptoms}\n\n")
            f.write(f"Diagnosis: {diagnosis}\n\n")
            f.write(f"Medication:\n{medication}\n\n")
            f.write(f"Instructions:\n{instructions}\n\n")
            f.write(f"Follow-up: {follow_up}\n")
        
        # Save document reference in database
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO DOCUMENT (Document_ID, Document_Path, Parent_ID, Parent_Type, Uploaded_At)
                VALUES (%s, %s, %s, %s, NOW())
                """,
                [document_id, file_path, patient_id, 'MedicalRecord']
            )
            connection.commit()
        
        # Redirect back to doctor dashboard
        return redirect(f'/doctor/dashboard/{doctor_id}/#appointments')
    
    # GET request - show the form
    with connection.cursor() as cursor:
        # Get appointment details
        cursor.execute(
            """
            SELECT 
                a.PATIENT_ID,
                u.Name as Patient_Name,
                a.Date,
                a.Time,
                a.Mode,
                a.Status,
                TIMESTAMPDIFF(YEAR, u.DOB, CURDATE()) as Patient_Age,
                u.Gender
            FROM APPOINTMENTS a
            JOIN USER u ON a.PATIENT_ID = u.USER_ID
            WHERE a.Appointment_ID = %s AND a.DOCTOR_ID = %s
            """,
            [appointment_id, doctor_id]
        )
        
        appointment = dictfetchall(cursor)
        
        if not appointment:
            return HttpResponse("<h1>Error</h1><p>Appointment not found or not authorized.</p>")
        
        appointment = appointment[0]
        
        # Get patient's medical history
        cursor.execute(
            """
            SELECT Date, Weight, Height, Blood_Pressure, Sugar
            FROM MEDICAL_HISTORY
            WHERE USER_ID = %s
            ORDER BY Date DESC
            LIMIT 5
            """,
            [appointment['PATIENT_ID']]
        )
        
        medical_history = dictfetchall(cursor)
        
        # Get previous prescriptions for this patient by this doctor
        cursor.execute(
            """
            SELECT d.Document_ID, d.Document_Path, d.Uploaded_At
            FROM DOCUMENT d
            WHERE d.Parent_ID = %s AND d.Parent_Type = 'MedicalRecord'
            ORDER BY d.Uploaded_At DESC
            LIMIT 5
            """,
            [appointment['PATIENT_ID']]
        )
        
        previous_prescriptions = dictfetchall(cursor)
    
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Write Prescription</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                line-height: 1.6;
                margin: 0;
                padding: 0;
                background-color: #f5f5f5;
                color: #333;
            }
            .container {
                max-width: 1000px;
                margin: 0 auto;
                padding: 20px;
            }
            .header {
                background-color: #2c5282;
                color: white;
                padding: 20px;
                text-align: center;
                border-radius: 5px 5px 0 0;
                margin-bottom: 20px;
            }
            .prescription-form {
                background-color: white;
                padding: 20px;
                border-radius: 5px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                margin-bottom: 20px;
            }
            .patient-info {
                background-color: #ebf8ff;
                padding: 15px;
                border-radius: 5px;
                margin-bottom: 20px;
                border-left: 4px solid #2c5282;
            }
            .form-section {
                margin-bottom: 20px;
            }
            .form-section h3 {
                color: #2c5282;
                border-bottom: 1px solid #ddd;
                padding-bottom: 5px;
            }
            .form-group {
                margin-bottom: 15px;
            }
            label {
                display: block;
                font-weight: bold;
                margin-bottom: 5px;
            }
            input, textarea, select {
                width: 100%;
                padding: 10px;
                border: 1px solid #ddd;
                border-radius: 5px;
                font-family: inherit;
                font-size: 16px;
            }
            textarea {
                height: 100px;
            }
            .action-buttons {
                margin-top: 20px;
                display: flex;
                gap: 10px;
            }
            .submit-button {
                background-color: #38a169;
                color: white;
                border: none;
                padding: 12px 20px;
                border-radius: 5px;
                cursor: pointer;
                font-size: 16px;
                font-weight: bold;
            }
            .cancel-button {
                background-color: #e53e3e;
                color: white;
                text-decoration: none;
                padding: 12px 20px;
                border-radius: 5px;
                font-size: 16px;
                display: inline-block;
                text-align: center;
            }
            .medical-history {
                margin-top: 20px;
            }
            .history-title {
                color: #2c5282;
                border-bottom: 1px solid #ddd;
                padding-bottom: 5px;
            }
            .history-table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 10px;
            }
            .history-table th {
                background-color: #2c5282;
                color: white;
                text-align: left;
                padding: 10px;
            }
            .history-table td {
                padding: 8px 10px;
                border-bottom: 1px solid #ddd;
            }
            .history-table tr:nth-child(even) {
                background-color: #f2f2f2;
            }
            .previous-prescriptions {
                margin-top: 20px;
            }
            .prescription-item {
                background-color: #f9f9f9;
                padding: 10px;
                margin-bottom: 10px;
                border-radius: 5px;
                border-left: 4px solid #718096;
            }
            .back-button {
                display: inline-block;
                background-color: #2c5282;
                color: white;
                padding: 10px 15px;
                text-decoration: none;
                border-radius: 5px;
                margin-bottom: 20px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Write Prescription</h1>
            </div>
            
            <a href="/doctor/dashboard/""" + str(doctor_id) + """/" class="back-button">← Back to Dashboard</a>
            
            <div class="patient-info">
                <h2>Patient Information</h2>
                <p><strong>Name:</strong> """ + appointment.get('Patient_Name', 'Unknown') + """</p>
                <p><strong>Age:</strong> """ + str(appointment.get('Patient_Age', 'N/A')) + """ years</p>
                <p><strong>Gender:</strong> """ + appointment.get('Gender', 'N/A') + """</p>
                <p><strong>Appointment Date:</strong> """ + str(appointment.get('Date', 'N/A')) + """</p>
                <p><strong>Appointment Time:</strong> """ + str(appointment.get('Time', 'N/A')) + """</p>
                <p><strong>Mode:</strong> """ + appointment.get('Mode', 'N/A') + """</p>
            </div>
            
            <div class="prescription-form">
                <form action="/doctor/prescription/""" + str(doctor_id) + """/""" + str(appointment_id) + """/" method="post">
                    <input type="hidden" name="patient_id" value=""" + str(appointment.get('PATIENT_ID', '')) + """>
                    
                    <div class="form-section">
                        <h3>Examination</h3>
                        <div class="form-group">
                            <label for="symptoms">Symptoms/Chief Complaint:</label>
                            <textarea id="symptoms" name="symptoms" required></textarea>
                        </div>
                        
                        <div class="form-group">
                            <label for="diagnosis">Diagnosis:</label>
                            <textarea id="diagnosis" name="diagnosis" required></textarea>
                        </div>
                    </div>
                    
                    <div class="form-section">
                        <h3>Treatment Plan</h3>
                        <div class="form-group">
                            <label for="medication">Medication (include dosage and frequency):</label>
                            <textarea id="medication" name="medication" required></textarea>
                        </div>
                        
                        <div class="form-group">
                            <label for="instructions">Instructions:</label>
                            <textarea id="instructions" name="instructions" required></textarea>
                        </div>
                        
                        <div class="form-group">
                            <label for="follow_up">Follow-up:</label>
                            <input type="text" id="follow_up" name="follow_up" required>
                        </div>
                    </div>
                    
                    <div class="action-buttons">
                        <button type="submit" class="submit-button">Save Prescription</button>
                        <a href="/doctor/dashboard/""" + str(doctor_id) + """/" class="cancel-button">Cancel</a>
                    </div>
                </form>
            </div>
            
            <div class="medical-history">
                <h2 class="history-title">Recent Medical History</h2>
    """
    
    if medical_history:
        html += """
                <table class="history-table">
                    <tr>
                        <th>Date</th>
                        <th>Weight</th>
                        <th>Height</th>
                        <th>Blood Pressure</th>
                        <th>Sugar</th>
                    </tr>
        """
        
        for record in medical_history:
            html += f"""
                    <tr>
                        <td>{record.get('Date', 'N/A')}</td>
                        <td>{record.get('Weight', 'N/A')}</td>
                        <td>{record.get('Height', 'N/A')}</td>
                        <td>{record.get('Blood_Pressure', 'N/A')}</td>
                        <td>{record.get('Sugar', 'N/A')}</td>
                    </tr>
            """
        
        html += """
                </table>
        """
    else:
        html += """
                <p>No medical history records available.</p>
        """
    
    html += """
            </div>
            
            <div class="previous-prescriptions">
                <h2 class="history-title">Previous Prescriptions</h2>
    """
    
    if previous_prescriptions:
        for prescription in previous_prescriptions:
            html += f"""
                <div class="prescription-item">
                    <p><strong>ID:</strong> {prescription.get('Document_ID', 'N/A')}</p>
                    <p><strong>Date:</strong> {prescription.get('Uploaded_At', 'N/A')}</p>
                    <p><strong>Path:</strong> {prescription.get('Document_Path', 'N/A')}</p>
                </div>
            """
    else:
        html += """
                <p>No previous prescriptions found.</p>
        """
    
    html += """
            </div>
        </div>
    </body>
    </html>
    """
    
    return HttpResponse(html)