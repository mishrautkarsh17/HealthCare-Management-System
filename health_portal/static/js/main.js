// Wait for document to load
document.addEventListener('DOMContentLoaded', function() {
    // Reset all error messages when the page loads
    document.querySelectorAll('.error-message').forEach(el => {
        el.textContent = '';
        el.style.display = 'none';
    });

    // Tab switching
    const tabs = document.querySelectorAll('.tab');
    const formContainers = document.querySelectorAll('.form-container');
    
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const targetForm = tab.getAttribute('data-form');
            
            // Update active tab
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            // Show target form
            formContainers.forEach(container => {
                container.classList.remove('active');
                if (container.id === targetForm) {
                    container.classList.add('active');
                }
            });

            // Reset any loading states
            resetLoadingStates();
        });
    });

    // Password visibility toggle
    const togglePasswordButtons = document.querySelectorAll('.toggle-password');
    togglePasswordButtons.forEach(button => {
        button.addEventListener('click', function() {
            const input = this.previousElementSibling;
            const type = input.getAttribute('type') === 'password' ? 'text' : 'password';
            input.setAttribute('type', type);
            this.classList.toggle('fa-eye');
            this.classList.toggle('fa-eye-slash');
        });
    });

    // Role-specific fields
    const roleSelect = document.getElementById('role');
    const doctorFields = document.getElementById('doctor-fields');
    const hospitalFields = document.getElementById('hospital-fields');

    roleSelect.addEventListener('change', function() {
        const selectedRole = this.value;
        
        // Hide all role-specific fields
        doctorFields.style.display = 'none';
        hospitalFields.style.display = 'none';
        
        // Show relevant fields based on selection
        if (selectedRole === 'Doctor') {
            doctorFields.style.display = 'block';
        } else if (selectedRole === 'Hospital') {
            hospitalFields.style.display = 'block';
        }
    });

    // Form submission handling
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const successContainer = document.getElementById('success-container');
    const successMessage = document.getElementById('success-message');

    function resetLoadingStates() {
        document.querySelectorAll('.submit-btn').forEach(button => {
            const btnText = button.querySelector('.btn-text');
            const loadingIcon = button.querySelector('.loading-icon');
            btnText.style.opacity = '1';
            loadingIcon.style.display = 'none';
            button.disabled = false;
        });
    }

    function showLoading(button) {
        const btnText = button.querySelector('.btn-text');
        const loadingIcon = button.querySelector('.loading-icon');
        btnText.style.opacity = '0';
        loadingIcon.style.display = 'inline-block';
        button.disabled = true;
    }

    function hideLoading(button) {
        const btnText = button.querySelector('.btn-text');
        const loadingIcon = button.querySelector('.loading-icon');
        btnText.style.opacity = '1';
        loadingIcon.style.display = 'none';
        button.disabled = false;
    }

    function showError(element, message) {
        element.textContent = message;
        element.classList.add('visible');
        setTimeout(() => {
            element.classList.remove('visible');
        }, 5000);
    }

    function showSuccess(message) {
        successMessage.textContent = message;
        successContainer.classList.add('active');
        setTimeout(() => {
            successContainer.classList.remove('active');
        }, 3000);
    }

    // Reset loading states when forms are reset
    loginForm.addEventListener('reset', resetLoadingStates);
    registerForm.addEventListener('reset', resetLoadingStates);

    loginForm.addEventListener('submit', async function(e) {
        e.preventDefault();
        const submitButton = this.querySelector('button[type="submit"]');
        const errorElement = document.getElementById('login-error');
        
        showLoading(submitButton);
        
        try {
            const formData = new FormData(this);
            const response = await fetch('/api/auth/login/', {
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRFToken': getCookie('csrftoken')
                }
            });
            
            const data = await response.json();
            
            if (response.ok) {
                showSuccess('Login successful!');
                setTimeout(() => {
                    window.location.href = data.redirect_url || '/dashboard/';
                }, 1500);
            } else {
                showError(errorElement, data.message || 'Login failed. Please try again.');
                hideLoading(submitButton);
            }
        } catch (error) {
            showError(errorElement, 'An error occurred. Please try again.');
            hideLoading(submitButton);
        }
    });

    registerForm.addEventListener('submit', async function(e) {
        e.preventDefault();
        const submitButton = this.querySelector('button[type="submit"]');
        const errorElement = document.getElementById('register-error');
        
        showLoading(submitButton);
        
        try {
            const formData = new FormData(this);
            const response = await fetch('/api/auth/register/', {
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRFToken': getCookie('csrftoken')
                }
            });
            
            const data = await response.json();
            
            if (response.ok) {
                showSuccess('Registration successful!');
                setTimeout(() => {
                    window.location.href = data.redirect_url || '/dashboard/';
                }, 1500);
            } else {
                showError(errorElement, data.message || 'Registration failed. Please try again.');
                hideLoading(submitButton);
            }
        } catch (error) {
            showError(errorElement, 'An error occurred. Please try again.');
            hideLoading(submitButton);
        }
    });

    // CSRF token helper function
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    // Initialize loading states
    resetLoadingStates();
}); 