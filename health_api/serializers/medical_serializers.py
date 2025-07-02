from rest_framework import serializers
from health_api.models import (
    Policy, ActivePolicies, MedicalHistory, GovtScheme, SchemeEligibility,
    HospitalDoctorAffiliation, Appointment, Claim, Document, MedicalRecord
)

class PolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = Policy
        fields = '__all__'

class ActivePoliciesSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivePolicies
        fields = '__all__'

class MedicalHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalHistory
        fields = '__all__'

class GovtSchemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = GovtScheme
        fields = '__all__'

class SchemeEligibilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = SchemeEligibility
        fields = '__all__'

class HospitalDoctorAffiliationSerializer(serializers.ModelSerializer):
    class Meta:
        model = HospitalDoctorAffiliation
        fields = '__all__'

class AppointmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appointment
        fields = '__all__'

class ClaimSerializer(serializers.ModelSerializer):
    class Meta:
        model = Claim
        fields = '__all__'

class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = '__all__'

class MedicalRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalRecord
        fields = '__all__' 