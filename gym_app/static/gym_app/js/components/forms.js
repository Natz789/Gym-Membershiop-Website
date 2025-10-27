document.addEventListener('DOMContentLoaded', function() {
    // Add loading state to forms on submit
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const submitBtn = form.querySelector('[type="submit"]');
            if (submitBtn && !submitBtn.disabled) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
                
                // Re-enable after 3 seconds (in case of validation errors)
                setTimeout(() => {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = submitBtn.dataset.originalText || 'Submit';
                }, 3000);
            }
        });
    });
    
    // Store original button text
    document.querySelectorAll('[type="submit"]').forEach(btn => {
        btn.dataset.originalText = btn.innerHTML;
    });
    
    // Auto-format phone numbers
    const phoneInputs = document.querySelectorAll('input[type="tel"]');
    phoneInputs.forEach(input => {
        input.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length > 11) value = value.slice(0, 11);
            e.target.value = value;
        });
    });
    
    // Auto-format currency inputs
    const currencyInputs = document.querySelectorAll('input[data-currency]');
    currencyInputs.forEach(input => {
        input.addEventListener('blur', function(e) {
            const value = parseFloat(e.target.value);
            if (!isNaN(value)) {
                e.target.value = value.toFixed(2);
            }
        });
    });
    
    // Add asterisk to required fields
    const requiredLabels = document.querySelectorAll('label:has(+ input[required]), label:has(+ select[required]), label:has(+ textarea[required])');
    requiredLabels.forEach(label => {
        if (!label.querySelector('.required-mark')) {
            const mark = document.createElement('span');
            mark.className = 'required-mark';
            mark.style.color = 'var(--danger)';
            mark.textContent = ' *';
            label.appendChild(mark);
        }
    });
});

