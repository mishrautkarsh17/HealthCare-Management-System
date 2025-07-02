from django.db import models

# Create your models here.

class User(models.Model):
    USER_ID = models.IntegerField(primary_key=True)
    Govt_ID = models.CharField(max_length=50, unique=True)
    Name = models.CharField(max_length=255)
    ROLE_CHOICES = [
        ('Patient', 'Patient'),
        ('Doctor', 'Doctor'),
        ('Hospital', 'Hospital'),
        ('Insurance_Provider', 'Insurance Provider'),
        ('Government', 'Government'),
    ]
    Role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    DOB = models.DateField(null=True, blank=True)
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]
    Gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)

    class Meta:
        db_table = 'USER'

class Address(models.Model):
    USER_ID = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, db_column='USER_ID')
    Street = models.CharField(max_length=255)
    City = models.CharField(max_length=100)
    State = models.CharField(max_length=100)
    Zip_Code = models.CharField(max_length=20)

    class Meta:
        db_table = 'ADDRESS'

class Contact(models.Model):
    USER_ID = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, db_column='USER_ID')
    Mobile = models.CharField(max_length=15)
    Email = models.CharField(max_length=255)
    Alternate_Mobile = models.CharField(max_length=15, null=True, blank=True)
    Alternate_Email = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = 'CONTACT'

class Credentials(models.Model):
    USER_ID = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, db_column='USER_ID')
    Username = models.CharField(max_length=50)
    Password = models.CharField(max_length=255)

    class Meta:
        db_table = 'CREDENTIALS'

class InsuranceProvider(models.Model):
    USER_ID = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, db_column='USER_ID')

    class Meta:
        db_table = 'INSURANCE_PROVIDER'

class Policy(models.Model):
    Policy_Number = models.IntegerField(primary_key=True)
    USER_ID = models.ForeignKey(InsuranceProvider, on_delete=models.CASCADE, db_column='USER_ID')
    Enrollment_Count = models.IntegerField()

    class Meta:
        db_table = 'POLICY'

class Patient(models.Model):
    USER_ID = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, db_column='USER_ID')

    class Meta:
        db_table = 'PATIENT'

class ActivePolicies(models.Model):
    USER_ID = models.ForeignKey(Patient, on_delete=models.CASCADE, db_column='USER_ID')
    Policy_Number = models.ForeignKey(Policy, on_delete=models.CASCADE, db_column='Policy_Number')

    class Meta:
        db_table = 'ACTIVE_POLICIES'
        unique_together = (('USER_ID', 'Policy_Number'),)

class MedicalHistory(models.Model):
    USER_ID = models.ForeignKey(Patient, on_delete=models.CASCADE, db_column='USER_ID')
    Date = models.DateField()
    Weight = models.FloatField()
    Height = models.FloatField()
    Blood_Pressure = models.CharField(max_length=20)
    Sugar = models.CharField(max_length=20)

    class Meta:
        db_table = 'MEDICAL_HISTORY'
        unique_together = (('Date', 'USER_ID'),)

class GovtScheme(models.Model):
    Scheme_ID = models.IntegerField(primary_key=True)
    Name = models.CharField(max_length=255)
    No_Of_Enrollments = models.IntegerField(default=0)

    class Meta:
        db_table = 'GOVT_SCHEME'

class SchemeEligibility(models.Model):
    USER_ID = models.ForeignKey(Patient, on_delete=models.CASCADE, db_column='USER_ID')
    Scheme_ID = models.ForeignKey(GovtScheme, on_delete=models.CASCADE, db_column='Scheme_ID')
    Is_Eligible = models.BooleanField()

    class Meta:
        db_table = 'SCHEME_ELIGIBILITY'
        unique_together = (('USER_ID', 'Scheme_ID'),)

class Doctor(models.Model):
    USER_ID = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, db_column='USER_ID')
    Specialization = models.CharField(max_length=255)
    License_Number = models.CharField(max_length=50, unique=True)

    class Meta:
        db_table = 'DOCTOR'

class Hospital(models.Model):
    USER_ID = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, db_column='USER_ID')
    Expertise = models.TextField(null=True, blank=True)
    Number_Of_Beds_Available = models.IntegerField(default=0)

    class Meta:
        db_table = 'HOSPITAL'

class HospitalDoctorAffiliation(models.Model):
    Doctor_ID = models.ForeignKey(Doctor, on_delete=models.CASCADE, db_column='Doctor_ID')
    Hospital_ID = models.ForeignKey(Hospital, on_delete=models.CASCADE, db_column='Hospital_ID')
    Date_Of_Joining = models.DateField()

    class Meta:
        db_table = 'HOSPITAL_DOCTOR_AFFILIATION'
        unique_together = (('Doctor_ID', 'Hospital_ID'),)

class Appointment(models.Model):
    Appointment_ID = models.AutoField(primary_key=True)
    DOCTOR_ID = models.ForeignKey(Doctor, on_delete=models.CASCADE, db_column='DOCTOR_ID')
    HOSPITAL_ID = models.ForeignKey(Hospital, on_delete=models.CASCADE, db_column='HOSPITAL_ID')
    PATIENT_ID = models.ForeignKey(Patient, on_delete=models.CASCADE, db_column='PATIENT_ID')
    Date = models.DateField()
    Time = models.TimeField()
    MODE_CHOICES = [
        ('In-Person', 'In-Person'),
        ('Telemedicine', 'Telemedicine'),
    ]
    Mode = models.CharField(max_length=20, choices=MODE_CHOICES)
    STATUS_CHOICES = [
        ('Scheduled', 'Scheduled'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]
    Status = models.CharField(max_length=20, choices=STATUS_CHOICES)

    class Meta:
        db_table = 'APPOINTMENTS'

class Claim(models.Model):
    CLAIM_ID = models.AutoField(primary_key=True)
    PATIENT_ID = models.ForeignKey(Patient, on_delete=models.CASCADE, db_column='PATIENT_ID')
    HOSPITAL_ID = models.ForeignKey(Hospital, on_delete=models.CASCADE, db_column='HOSPITAL_ID')
    INSURANCE_PROVIDER_ID = models.ForeignKey(InsuranceProvider, on_delete=models.CASCADE, db_column='INSURANCE_PROVIDER_ID')
    Policy_Number = models.ForeignKey(Policy, on_delete=models.CASCADE, db_column='Policy_Number')
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]
    Status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    Claim_Date = models.DateField()
    Amount_Covered = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'CLAIM'

class Document(models.Model):
    Document_ID = models.IntegerField(primary_key=True)
    Document_Path = models.TextField()
    Parent_ID = models.IntegerField()
    PARENT_TYPE_CHOICES = [
        ('Policy', 'Policy'),
        ('MedicalRecord', 'MedicalRecord'),
        ('GovtScheme', 'GovtScheme'),
        ('Other', 'Other'),
    ]
    Parent_Type = models.CharField(max_length=20, choices=PARENT_TYPE_CHOICES)
    Uploaded_At = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'DOCUMENT'

class MedicalRecord(models.Model):
    Record_ID = models.IntegerField(primary_key=True)
    USER_ID_Patient = models.ForeignKey(Patient, on_delete=models.CASCADE, db_column='USER_ID_Patient')
    USER_ID_Doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, db_column='USER_ID_Doctor')
    USER_ID_Hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, db_column='USER_ID_Hospital')
    Diagnosis = models.TextField()
    Date = models.DateField()

    class Meta:
        db_table = 'MEDICAL_RECORDS'
