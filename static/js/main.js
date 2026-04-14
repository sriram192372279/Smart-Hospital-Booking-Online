// Main JS for SmartEase

document.addEventListener('DOMContentLoaded', () => {
    console.log('SmartEase Medical System Initialized');
    
    // Theme Toggle Logic
    const themeToggle = document.getElementById('theme-toggle');
    const themeIcon = document.getElementById('theme-icon');
    const body = document.body;

    // Check for saved theme
    if (localStorage.getItem('theme') === 'light') {
        body.setAttribute('data-theme', 'light');
        themeIcon.classList.replace('fa-moon', 'fa-sun');
    }

    if(themeToggle) {
        themeToggle.addEventListener('click', () => {
            if (body.getAttribute('data-theme') === 'dark') {
                body.setAttribute('data-theme', 'light');
                themeIcon.classList.replace('fa-moon', 'fa-sun');
                localStorage.setItem('theme', 'light');
            } else {
                body.setAttribute('data-theme', 'dark');
                themeIcon.classList.replace('fa-sun', 'fa-moon');
                localStorage.setItem('theme', 'dark');
            }
        });
    }

    // Smooth Scroll for anchor links (if any)
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if(target) {
                target.scrollIntoView({
                    behavior: 'smooth'
                });
            }
        });
    });

    // Appointment Booking Spinner Logic
    const bookingForm = document.querySelector('form[action^="/book/"]');
    if (bookingForm) {
        bookingForm.addEventListener('submit', (e) => {
            const btn = bookingForm.querySelector('button');
            btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Processing...';
            btn.disabled = true;
        });
    }

    // Success Animation for Booking (if flash message contains "success")
    const successAlert = document.querySelector('.alert-success');
    if (successAlert) {
        gsap.to(successAlert, { scale: 1.05, duration: 0.3, repeat: 1, yoyo: true });
    }
});
