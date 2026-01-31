// Registration Modal with Direct Payment via Pakasir

let selectedDonationAmount = 0;
let paymentData = null;

async function loadDonationProgress() {
    try {
        const response = await fetch('/api/donation/progress');
        const data = await response.json();

        const percentage = data.percentage || 0;
        const collected = data.total || 0;
        const count = data.count || 0;

        document.getElementById('modal-progress-bar').style.width = percentage + '%';
        document.getElementById('modal-progress-bar').textContent = Math.round(percentage) + '%';
        document.getElementById('modal-collected').textContent = 'Rp ' + collected.toLocaleString('id-ID');
        document.getElementById('modal-supporter-count').textContent = count;
    } catch (error) {
        console.error('Failed to load donation progress:', error);
    }
}

function showRegistrationModal() {
    // Validate form first
    const form = document.querySelector('form');
    if (!form.checkValidity()) {
        form.reportValidity();
        return;
    }

    // Check password match
    const password = document.querySelector('input[name="password"]').value;
    const confirmPassword = document.querySelector('input[name="confirm_password"]').value;

    if (password !== confirmPassword) {
        alert('Password dan konfirmasi password tidak cocok');
        return;
    }

    // Show modal
    document.getElementById('registrationModal').style.display = 'flex';
    loadDonationProgress();
}

function closeRegistrationModal() {
    document.getElementById('registrationModal').style.display = 'none';
    // Reset payment state
    paymentData = null;
    selectedDonationAmount = 0;
    hidePaymentSection();
}

function proceedRegistration() {
    // Submit the form directly (free registration)
    document.querySelector('form').submit();
}

function selectDonationTier(amount) {
    selectedDonationAmount = amount;

    // Update UI
    document.querySelectorAll('.donation-tier-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    event.target.closest('.donation-tier-btn').classList.add('selected');
}

async function proceedWithDonation() {
    if (selectedDonationAmount === 0) {
        alert('Silakan pilih jumlah donasi terlebih dahulu');
        return;
    }

    try {
        const btn = event.target;
        btn.disabled = true;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Membuat Pembayaran...';

        // Get user data from form
        const email = document.querySelector('input[name="email"]').value;
        const name = document.querySelector('input[name="name"]').value;

        // Create payment via API (guest payment - before registration)
        const response = await fetch('/api/donate/guest', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                amount: selectedDonationAmount,
                email: email,
                name: name,
                payment_method: 'qris'
            })
        });

        const data = await response.json();

        if (!data.success) {
            throw new Error(data.error || 'Gagal membuat pembayaran');
        }

        // Save payment data
        paymentData = data.payment;

        // Save to sessionStorage for after registration
        sessionStorage.setItem('pendingPayment', JSON.stringify({
            order_id: data.order_id,
            amount: selectedDonationAmount,
            email: email
        }));

        // Show payment section
        showPaymentSection(data.payment, data.order_id);

        btn.disabled = false;
        btn.innerHTML = '<i class="fas fa-heart"></i> Donasi & Daftar';

    } catch (error) {
        alert('Terjadi kesalahan: ' + error.message);
        event.target.disabled = false;
        event.target.innerHTML = '<i class="fas fa-heart"></i> Donasi & Daftar';
    }
}

function showPaymentSection(payment, orderId) {
    // Hide tier selection and show payment
    document.getElementById('tier-selection-section').style.display = 'none';
    document.getElementById('payment-display-section').style.display = 'block';

    // Display payment info
    document.getElementById('payment-order-id').textContent = orderId;
    document.getElementById('payment-total').textContent = 'Rp ' + payment.total_payment.toLocaleString('id-ID');
    document.getElementById('payment-expired').textContent = new Date(payment.expired_at).toLocaleString('id-ID');

    // Generate QR code
    const qrContainer = document.getElementById('qr-code-container');
    qrContainer.innerHTML = '';

    if (typeof QRCode !== 'undefined') {
        new QRCode(qrContainer, {
            text: payment.payment_number,
            width: 256,
            height: 256
        });
    } else {
        qrContainer.innerHTML = `<div style="padding: 1rem; background: white; border-radius: 8px; word-break: break-all; font-size: 0.75rem; color: #1f2937;">${payment.payment_number}</div>`;
    }

    // Start checking payment status
    checkPaymentStatus(orderId);
}

function hidePaymentSection() {
    document.getElementById('tier-selection-section').style.display = 'block';
    document.getElementById('payment-display-section').style.display = 'none';
}

let paymentCheckInterval = null;

async function checkPaymentStatus(orderId) {
    // Clear any existing interval
    if (paymentCheckInterval) {
        clearInterval(paymentCheckInterval);
    }

    // Check every 3 seconds
    paymentCheckInterval = setInterval(async () => {
        try {
            const response = await fetch(`/api/donation/check-status/${orderId}`);
            const data = await response.json();

            if (data.status === 'verified' || data.status === 'completed') {
                clearInterval(paymentCheckInterval);

                // Payment successful!
                alert('Pembayaran berhasil! Akun Anda akan mendapat status Supporter setelah registrasi.');

                // Submit registration form
                document.querySelector('form').submit();
            }
        } catch (error) {
            console.error('Error checking payment status:', error);
        }
    }, 3000);
}

// Close modal on outside click
if (document.getElementById('registrationModal')) {
    document.getElementById('registrationModal').addEventListener('click', function (e) {
        if (e.target === this) {
            closeRegistrationModal();
        }
    });
}

// Close modal on ESC key
document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && document.getElementById('registrationModal')) {
        closeRegistrationModal();
    }
});

// Cleanup on page unload
window.addEventListener('beforeunload', function () {
    if (paymentCheckInterval) {
        clearInterval(paymentCheckInterval);
    }
});
