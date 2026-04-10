document.addEventListener('DOMContentLoaded', function() {
    
    /* =========================================
       1. DASHBOARD CHART CONFIGURATION
       ========================================= */
    const ctx = document.getElementById('financeChart');
    
    if (ctx) {
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                datasets: [{
                    label: 'Balance History ($)',
                    data: [12000, 19000, 3000, 5000, 22000, 24500],
                    borderColor: '#0d6efd', // Bootstrap Primary Blue
                    backgroundColor: 'rgba(13, 110, 253, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4 // Makes the line curvy
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: {
                            color: '#f0f0f0'
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }

    /* =========================================
       2. LOAN CALCULATOR FUNCTIONALITY
       ========================================= */
    const loanBtn = document.getElementById('calculateLoan');

    if (loanBtn) {
        loanBtn.addEventListener('click', function() {
            // Get DOM elements
            const amountInput = document.getElementById('loanAmount');
            const rateInput = document.getElementById('loanRate');
            const termInput = document.getElementById('loanTerm'); // Optional: Loan Term in years
            const resultDisplay = document.getElementById('loanResult');

            // Parse values
            const amount = parseFloat(amountInput.value);
            const rate = parseFloat(rateInput.value);
            const years = termInput ? parseFloat(termInput.value) : 1; // Default to 1 year if input missing

            // Validation
            if (isNaN(amount) || isNaN(rate) || amount <= 0) {
                resultDisplay.innerHTML = '<div class="alert alert-danger mt-3">Please enter valid numbers.</div>';
                return;
            }

            // Calculation Logic
            // Formula: M = P [ i(1 + i)^n ] / [ (1 + i)^n – 1 ]
            const months = years * 12;
            const monthlyRate = (rate / 100) / 12;
            let monthlyPayment = 0;

            if (rate === 0) {
                monthlyPayment = amount / months;
            } else {
                monthlyPayment = (amount * monthlyRate) / (1 - Math.pow(1 + monthlyRate, -months));
            }

            // Display Result
            resultDisplay.innerHTML = `
                <div class="alert alert-success mt-3 text-center">
                    <h5 class="alert-heading">Estimated Payment</h5>
                    <h2 class="fw-bold">$${monthlyPayment.toFixed(2)}</h2>
                    <p class="mb-0"><small>per month for ${months} months</small></p>
                </div>
            `;
        });
    }
});