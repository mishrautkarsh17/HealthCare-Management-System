"""
URL configuration for health_portal project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from health_api import views
from health_api import auth_views
from rest_framework_simplejwt.views import TokenRefreshView
from . import views as portal_views

router = DefaultRouter()
# User-related routes
router.register(r'users', views.UserViewSet)
router.register(r'addresses', views.AddressViewSet)
router.register(r'contacts', views.ContactViewSet)
router.register(r'credentials', views.CredentialsViewSet)
router.register(r'insurance-providers', views.InsuranceProviderViewSet)
router.register(r'patients', views.PatientViewSet)
router.register(r'doctors', views.DoctorViewSet)
router.register(r'hospitals', views.HospitalViewSet)

# Medical-related routes
router.register(r'policies', views.PolicyViewSet)
router.register(r'active-policies', views.ActivePoliciesViewSet)
router.register(r'medical-history', views.MedicalHistoryViewSet)
router.register(r'govt-schemes', views.GovtSchemeViewSet)
router.register(r'scheme-eligibility', views.SchemeEligibilityViewSet)
router.register(r'hospital-doctor-affiliations', views.HospitalDoctorAffiliationViewSet)
router.register(r'appointments', views.AppointmentViewSet)
router.register(r'claims', views.ClaimViewSet)
router.register(r'documents', views.DocumentViewSet)
router.register(r'medical-records', views.MedicalRecordViewSet)

urlpatterns = [
    path('', portal_views.index, name='index'),  # Frontend landing page
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    
    # Authentication endpoints
    path('api/auth/register/', auth_views.register_user, name='register'),
    path('api/auth/login/', auth_views.login_user, name='login'),
    path('api/auth/logout/', auth_views.logout_user, name='logout'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/profile/<int:user_id>/', auth_views.get_user_profile, name='user_profile'),
    
    # Success pages
    path('login/success/', portal_views.login_success, name='login_success'),
    path('register/success/', portal_views.register_success, name='register_success'),
    
    # Dashboard routes
    path('patient/dashboard/', portal_views.patient_dashboard_default, name='patient_dashboard_default'),
    path('patient/dashboard/2/', portal_views.patient_dashboard, {'user_id': 2}, name='patient_dashboard_2'),
    path('patient/dashboard/<int:user_id>/', portal_views.patient_dashboard, name='patient_dashboard'),
    path('patient/dashboard/<int:user_id>', portal_views.patient_dashboard, name='patient_dashboard_no_slash'),
    
    # Doctor dashboard routes
    path('doctor/dashboard/<int:user_id>/', portal_views.doctor_dashboard, name='doctor_dashboard'),
    path('doctor/dashboard/<int:user_id>', portal_views.doctor_dashboard, name='doctor_dashboard_no_slash'),
    
    # Hospital dashboard route
    path('hospital/dashboard/<int:user_id>/', portal_views.hospital_dashboard, name='hospital_dashboard'),
    
    # Hospital data API endpoints
    path('api/hospital/patient-footfall/<int:hospital_id>/', portal_views.hospital_patient_footfall_api, name='hospital_patient_footfall_api'),
    path('api/hospital/revenue/<int:hospital_id>/', portal_views.hospital_revenue_api, name='hospital_revenue_api'),
    
    # Insurance provider dashboard route
    path('insurance/dashboard/<int:user_id>/', portal_views.insurance_dashboard, name='insurance_dashboard'),
    
    # Insurance provider API endpoints
    path('api/insurance/fraud-detection/<int:provider_id>/', portal_views.insurance_fraud_detection_api, name='insurance_fraud_detection_api'),
    
    # Appointment booking routes
    path('patient/book-appointment/<int:user_id>/', portal_views.book_appointment_form, name='book_appointment_form'),
    path('patient/book-appointment/submit/<int:user_id>/', portal_views.submit_appointment, name='submit_appointment'),
    
    # Debug endpoint - remove in production
    path('api/debug/users/', auth_views.debug_users, name='debug_users'),
    
    # Existing API endpoints
    path('api/user-detail/<int:user_id>/', views.user_detail),
    path('api/patient-medical-history/<int:patient_id>/', views.patient_medical_history),
    path('api/doctor-appointments/<int:doctor_id>/', views.doctor_appointments),
    path('api/hospital-doctors/<int:hospital_id>/', views.hospital_doctors),
    path('api/patient-active-policies/<int:patient_id>/', views.patient_active_policies),
    path('api/patient-appointments/<int:patient_id>/', views.patient_appointments, name='patient_appointments'),
    path('api-auth/', include('rest_framework.urls')),
    path('doctor/prescription/<int:doctor_id>/<int:appointment_id>/', portal_views.write_prescription, name='write_prescription'),
]
