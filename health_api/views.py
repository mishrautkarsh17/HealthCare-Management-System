from django.shortcuts import render
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.db import connection
import json
from datetime import datetime

from .models import (
    User, Address, Contact, Credentials, InsuranceProvider, 
    Policy, Patient, ActivePolicies, MedicalHistory, GovtScheme, 
    SchemeEligibility, Doctor, Hospital, HospitalDoctorAffiliation, 
    Appointment, Claim, Document, MedicalRecord
)

from health_api.serializers import *

# Create your views here.

# User-related ViewSets
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

class AddressViewSet(viewsets.ModelViewSet):
    queryset = Address.objects.all()
    serializer_class = AddressSerializer

class ContactViewSet(viewsets.ModelViewSet):
    queryset = Contact.objects.all()
    serializer_class = ContactSerializer

class CredentialsViewSet(viewsets.ModelViewSet):
    queryset = Credentials.objects.all()
    serializer_class = CredentialsSerializer

class InsuranceProviderViewSet(viewsets.ModelViewSet):
    queryset = InsuranceProvider.objects.all()
    serializer_class = InsuranceProviderSerializer

class PatientViewSet(viewsets.ModelViewSet):
    queryset = Patient.objects.all()
    serializer_class = PatientSerializer

class DoctorViewSet(viewsets.ModelViewSet):
    queryset = Doctor.objects.all()
    serializer_class = DoctorSerializer

class HospitalViewSet(viewsets.ModelViewSet):
    queryset = Hospital.objects.all()
    serializer_class = HospitalSerializer

# Medical-related ViewSets
class PolicyViewSet(viewsets.ModelViewSet):
    queryset = Policy.objects.all()
    serializer_class = PolicySerializer

class ActivePoliciesViewSet(viewsets.ModelViewSet):
    queryset = ActivePolicies.objects.all()
    serializer_class = ActivePoliciesSerializer

class MedicalHistoryViewSet(viewsets.ModelViewSet):
    queryset = MedicalHistory.objects.all()
    serializer_class = MedicalHistorySerializer

class GovtSchemeViewSet(viewsets.ModelViewSet):
    queryset = GovtScheme.objects.all()
    serializer_class = GovtSchemeSerializer

class SchemeEligibilityViewSet(viewsets.ModelViewSet):
    queryset = SchemeEligibility.objects.all()
    serializer_class = SchemeEligibilitySerializer

class HospitalDoctorAffiliationViewSet(viewsets.ModelViewSet):
    queryset = HospitalDoctorAffiliation.objects.all()
    serializer_class = HospitalDoctorAffiliationSerializer

class AppointmentViewSet(viewsets.ModelViewSet):
    queryset = Appointment.objects.all()
    serializer_class = AppointmentSerializer

class ClaimViewSet(viewsets.ModelViewSet):
    queryset = Claim.objects.all()
    serializer_class = ClaimSerializer

class DocumentViewSet(viewsets.ModelViewSet):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer

class MedicalRecordViewSet(viewsets.ModelViewSet):
    queryset = MedicalRecord.objects.all()
    serializer_class = MedicalRecordSerializer

# Custom API endpoints
@api_view(['GET'])
def user_detail(request, user_id):
    """Get detailed user information including address and contact"""
    user = get_object_or_404(User, USER_ID=user_id)
    serializer = UserDetailSerializer(user)
    return Response(serializer.data)

@api_view(['GET'])
def patient_medical_history(request, patient_id):
    """Get medical history for a patient"""
    history = MedicalHistory.objects.filter(USER_ID=patient_id).order_by('-Date')
    serializer = MedicalHistorySerializer(history, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def doctor_appointments(request, doctor_id):
    """Get appointments for a doctor"""
    appointments = Appointment.objects.filter(DOCTOR_ID=doctor_id).order_by('Date', 'Time')
    serializer = AppointmentSerializer(appointments, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def hospital_doctors(request, hospital_id):
    """Get all doctors affiliated with a hospital"""
    affiliations = HospitalDoctorAffiliation.objects.filter(Hospital_ID=hospital_id)
    doctor_ids = [affiliation.Doctor_ID.USER_ID for affiliation in affiliations]
    doctors = Doctor.objects.filter(USER_ID__in=doctor_ids)
    serializer = DoctorSerializer(doctors, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def patient_active_policies(request, patient_id):
    """Get all active policies for a patient"""
    active_policies = ActivePolicies.objects.filter(USER_ID=patient_id)
    policy_numbers = [ap.Policy_Number.Policy_Number for ap in active_policies]
    policies = Policy.objects.filter(Policy_Number__in=policy_numbers)
    serializer = PolicySerializer(policies, many=True)
    return Response(serializer.data)

def dictfetchall(cursor):
    """Return all rows from a cursor as a list of dictionaries"""
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def patient_appointments(request, patient_id):
    """Get upcoming and missed appointments for a patient"""
    try:
        with connection.cursor() as cursor:
            # Fetch all appointments for this patient with doctor and hospital details
            cursor.execute(
                """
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
                    hu.Name as Hospital_Name,
                    CASE
                        WHEN STR_TO_DATE(CONCAT(a.Date, ' ', a.Time), '%%Y-%%m-%%d %%H:%%i') > NOW() AND a.Status = 'Confirmed' THEN 'Upcoming'
                        WHEN STR_TO_DATE(CONCAT(a.Date, ' ', a.Time), '%%Y-%%m-%%d %%H:%%i') < NOW() AND a.Status = 'Pending' THEN 'Missed'
                        WHEN STR_TO_DATE(CONCAT(a.Date, ' ', a.Time), '%%Y-%%m-%%d %%H:%%i') < NOW() AND a.Status = 'Confirmed' THEN 'Past'
                        ELSE a.Status 
                    END as Appointment_Status
                FROM APPOINTMENTS a
                LEFT JOIN DOCTOR d ON a.DOCTOR_ID = d.USER_ID
                LEFT JOIN USER du ON d.USER_ID = du.USER_ID
                LEFT JOIN HOSPITAL h ON a.HOSPITAL_ID = h.USER_ID
                LEFT JOIN USER hu ON h.USER_ID = hu.USER_ID
                WHERE a.PATIENT_ID = %s
                ORDER BY STR_TO_DATE(CONCAT(a.Date, ' ', a.Time), '%%Y-%%m-%%d %%H:%%i')
                """,
                [patient_id]
            )
            
            all_appointments = dictfetchall(cursor)
            
            # Organize appointments by status
            upcoming_appointments = []
            missed_appointments = []
            past_appointments = []
            other_appointments = []
            
            for appointment in all_appointments:
                status = appointment.get('Appointment_Status')
                if status == 'Upcoming':
                    upcoming_appointments.append(appointment)
                elif status == 'Missed':
                    missed_appointments.append(appointment)
                elif status == 'Past':
                    past_appointments.append(appointment)
                else:
                    other_appointments.append(appointment)
            
            return JsonResponse({
                'upcoming_appointments': upcoming_appointments,
                'missed_appointments': missed_appointments,
                'past_appointments': past_appointments,
                'other_appointments': other_appointments
            }, safe=False)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
