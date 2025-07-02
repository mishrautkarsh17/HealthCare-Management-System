from django.http import JsonResponse
from django.db import connection
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
import json
import hashlib
import uuid
import datetime

def dictfetchall(cursor):
    """Return all rows from a cursor as a list of dictionaries"""
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def hash_password(password):
    """Hash a password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def get_tokens_for_user(user_id, role):
    """Generate JWT tokens for a user"""
    refresh = RefreshToken()
    refresh['user_id'] = user_id
    refresh['role'] = role

    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }

@csrf_exempt
@api_view(['POST'])
def register_user(request):
    """Register a new user with raw SQL"""
    try:
        data = request.data
        role = data.get('role')
        
        # Check if required fields are present
        required_fields = ['govt_id', 'name', 'role', 'username', 'password']
        for field in required_fields:
            if field not in data:
                return Response({'error': f'Field {field} is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if username already exists
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT USER_ID FROM CREDENTIALS WHERE Username = %s
                """,
                [data['username']]
            )
            username_exists = cursor.fetchone()
            if username_exists:
                return Response({'error': 'Username already exists'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if Govt_ID already exists
            cursor.execute(
                """
                SELECT USER_ID FROM USER WHERE Govt_ID = %s
                """,
                [data['govt_id']]
            )
            govt_id_exists = cursor.fetchone()
            if govt_id_exists:
                return Response({'error': 'Government ID already exists'}, status=status.HTTP_400_BAD_REQUEST)
            
            # For doctors, check if license number already exists
            if role == 'Doctor' and 'license_number' in data:
                cursor.execute(
                    """
                    SELECT USER_ID FROM DOCTOR WHERE License_Number = %s
                    """,
                    [data['license_number']]
                )
                license_exists = cursor.fetchone()
                if license_exists:
                    return Response({'error': 'License number already exists'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Generate a user ID
        user_id = int(uuid.uuid4().int % 100000000)  # Simple way to generate a numeric ID
        
        # Store plain password for compatibility with existing database
        plain_password = data['password']
        
        # Start a transaction
        with connection.cursor() as cursor:
            try:
                cursor.execute("START TRANSACTION")
                
                # Insert into USER table
                cursor.execute(
                    """
                    INSERT INTO USER (USER_ID, Govt_ID, Name, Role, DOB, Gender) 
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    [
                        user_id, 
                        data['govt_id'], 
                        data['name'], 
                        data['role'],
                        data.get('dob'),
                        data.get('gender')
                    ]
                )
                
                # Insert into CREDENTIALS table with plain password
                cursor.execute(
                    """
                    INSERT INTO CREDENTIALS (USER_ID, Username, Password) 
                    VALUES (%s, %s, %s)
                    """,
                    [user_id, data['username'], plain_password]
                )
                
                # Insert address if provided
                if all(key in data for key in ['street', 'city', 'state', 'zip_code']):
                    cursor.execute(
                        """
                        INSERT INTO ADDRESS (USER_ID, Street, City, State, Zip_Code) 
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        [
                            user_id, 
                            data['street'], 
                            data['city'], 
                            data['state'],
                            data['zip_code']
                        ]
                    )
                
                # Insert contact if provided
                if all(key in data for key in ['mobile', 'email']):
                    cursor.execute(
                        """
                        INSERT INTO CONTACT (USER_ID, Mobile, Email, Alternate_Mobile, Alternate_Email) 
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        [
                            user_id, 
                            data['mobile'], 
                            data['email'], 
                            data.get('alternate_mobile'),
                            data.get('alternate_email')
                        ]
                    )
                
                # Role-specific inserts
                if role == 'Patient':
                    cursor.execute(
                        """
                        INSERT INTO PATIENT (USER_ID) 
                        VALUES (%s)
                        """,
                        [user_id]
                    )
                elif role == 'Doctor':
                    if not all(key in data for key in ['specialization', 'license_number']):
                        cursor.execute("ROLLBACK")
                        return Response(
                            {'error': 'Specialization and license_number are required for doctors'}, 
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    
                    cursor.execute(
                        """
                        INSERT INTO DOCTOR (USER_ID, Specialization, License_Number) 
                        VALUES (%s, %s, %s)
                        """,
                        [user_id, data['specialization'], data['license_number']]
                    )
                elif role == 'Hospital':
                    cursor.execute(
                        """
                        INSERT INTO HOSPITAL (USER_ID, Expertise, Number_Of_Beds_Available) 
                        VALUES (%s, %s, %s)
                        """,
                        [user_id, data.get('expertise'), data.get('beds', 0)]
                    )
                elif role == 'Insurance_Provider':
                    cursor.execute(
                        """
                        INSERT INTO INSURANCE_PROVIDER (USER_ID) 
                        VALUES (%s)
                        """,
                        [user_id]
                    )
                else:
                    cursor.execute("ROLLBACK")
                    return Response(
                        {'error': f'Invalid role: {role}'}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                cursor.execute("COMMIT")
                
                # Generate JWT tokens
                tokens = get_tokens_for_user(user_id, role)
                
                return Response({
                    'message': 'Registration successful',
                    'user_id': user_id,
                    'tokens': tokens,
                    'redirect_url': '/register/success/'
                }, status=status.HTTP_201_CREATED)
                
            except Exception as e:
                cursor.execute("ROLLBACK")
                return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@csrf_exempt
@api_view(['POST'])
def login_user(request):
    """Login a user with raw SQL"""
    try:
        data = request.data
        username = data.get('username')
        password = data.get('password')
        
        print(f"Login attempt: Username={username}")
        
        if not username or not password:
            return Response(
                {'error': 'Username and password are required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Query the database to check if the username exists (case-insensitive)
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT c.USER_ID, c.Password, c.Username
                FROM CREDENTIALS c
                WHERE LOWER(c.Username) = LOWER(%s)
                """,
                [username]
            )
            
            user_credentials = cursor.fetchone()
            
            if not user_credentials:
                print(f"User not found: {username}")
                # Debug info - list available usernames
                cursor.execute("SELECT Username FROM CREDENTIALS LIMIT 10")
                available = [row[0] for row in cursor.fetchall()]
                print(f"Available usernames (first 10): {available}")
                return Response(
                    {'error': 'User not found. Please check your username.'}, 
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            stored_user_id, stored_password, actual_username = user_credentials
            print(f"User found: ID={stored_user_id}, Username={actual_username}")
            
            # Check password - attempt direct comparison first (for existing DB entries)
            # If that fails, try with our hash function (for new registrations)
            hashed_input_password = hash_password(password)
            
            print(f"Password check: Stored={stored_password}")
            print(f"Input pass direct: {password}")
            print(f"Input pass hashed: {hashed_input_password}")
            
            if password != stored_password and hashed_input_password != stored_password:
                print("Password mismatch")
                return Response(
                    {'error': 'Incorrect password. Please try again.'}, 
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            print("Password matched")
            
            # Get user role
            cursor.execute(
                """
                SELECT Role 
                FROM USER
                WHERE USER_ID = %s
                """,
                [stored_user_id]
            )
            
            role_result = cursor.fetchone()
            if not role_result:
                return Response(
                    {'error': 'User data is incomplete. Please contact support.'}, 
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            role = role_result[0]
            
            # Generate JWT tokens
            tokens = get_tokens_for_user(stored_user_id, role)
            
            # Simple debug print to see what's happening
            print(f"Login successful for user: {username}, role: {role}")
            
            # Determine the redirect URL based on user role
            redirect_url = f'/login/success/?user_id={stored_user_id}'
            if role == 'Patient':
                redirect_url = f'/patient/dashboard/{stored_user_id}/'
            elif role == 'Doctor':
                redirect_url = f'/doctor/dashboard/{stored_user_id}/'
            elif role == 'Hospital':
                redirect_url = f'/hospital/dashboard/{stored_user_id}/'
            elif role == 'Insurance_Provider':
                redirect_url = f'/insurance/dashboard/{stored_user_id}/'
            
            print(f"Sending redirect_url: {redirect_url}")
                
            return Response({
                'message': 'Login successful',
                'user_id': stored_user_id,
                'role': role,
                'tokens': tokens,
                'redirect_url': redirect_url
            }, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def get_user_profile(request, user_id):
    """Get user profile with role-specific data"""
    try:
        with connection.cursor() as cursor:
            # Get basic user info
            cursor.execute(
                """
                SELECT u.USER_ID, u.Govt_ID, u.Name, u.Role, u.DOB, u.Gender
                FROM USER u
                WHERE u.USER_ID = %s
                """,
                [user_id]
            )
            
            user_results = dictfetchall(cursor)
            
            if not user_results:
                return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
            
            user_data = user_results[0]
            
            # Get address
            cursor.execute(
                """
                SELECT Street, City, State, Zip_Code
                FROM ADDRESS
                WHERE USER_ID = %s
                """,
                [user_id]
            )
            
            address_results = dictfetchall(cursor)
            if address_results:
                user_data['address'] = address_results[0]
            
            # Get contact
            cursor.execute(
                """
                SELECT Mobile, Email, Alternate_Mobile, Alternate_Email
                FROM CONTACT
                WHERE USER_ID = %s
                """,
                [user_id]
            )
            
            contact_results = dictfetchall(cursor)
            if contact_results:
                user_data['contact'] = contact_results[0]
            
            # Get role-specific data
            role = user_data['Role']
            
            if role == 'Doctor':
                cursor.execute(
                    """
                    SELECT Specialization, License_Number
                    FROM DOCTOR
                    WHERE USER_ID = %s
                    """,
                    [user_id]
                )
                doctor_results = dictfetchall(cursor)
                if doctor_results:
                    user_data['doctor_details'] = doctor_results[0]
            
            elif role == 'Hospital':
                cursor.execute(
                    """
                    SELECT Expertise, Number_Of_Beds_Available
                    FROM HOSPITAL
                    WHERE USER_ID = %s
                    """,
                    [user_id]
                )
                hospital_results = dictfetchall(cursor)
                if hospital_results:
                    user_data['hospital_details'] = hospital_results[0]
            
            elif role == 'Patient':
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
                policy_results = dictfetchall(cursor)
                if policy_results:
                    user_data['active_policies'] = policy_results
            
            return Response(user_data, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def debug_users(request):
    """Debug function to view users in the database (for development only)"""
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT u.USER_ID, u.Govt_ID, u.Name, u.Role, c.Username, c.Password
                FROM USER u
                LEFT JOIN CREDENTIALS c ON u.USER_ID = c.USER_ID
                LIMIT 20
                """
            )
            
            results = dictfetchall(cursor)
            
            return Response({
                'users': results
            })
    
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@csrf_exempt
@api_view(['POST'])
def logout_user(request):
    """Logout a user by clearing their tokens"""
    try:
        # Frontend should clear localStorage tokens
        return Response({
            'message': 'Logout successful',
            'redirect_url': '/'
        }, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR) 