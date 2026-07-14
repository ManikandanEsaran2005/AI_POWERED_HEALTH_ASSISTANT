document.addEventListener('DOMContentLoaded', function() {
    // 1. Initialize Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // 2. Fetch Vitals Chart Data if canvas exists
    const vitalsChartEl = document.getElementById('vitalsChart');
    if (vitalsChartEl) {
        fetch('/api/health-charts-data')
            .then(response => response.json())
            .then(data => {
                renderVitalsChart(vitalsChartEl, data);
            })
            .catch(err => console.error("Error loading charts: ", err));
    }
});

function renderVitalsChart(canvas, chartData) {
    if (typeof Chart === 'undefined') {
        console.warn("Chart.js is not loaded.");
        return;
    }
    
    new Chart(canvas, {
        type: 'line',
        data: {
            labels: chartData.dates,
            datasets: [
                {
                    label: 'Systolic BP (mmHg)',
                    data: chartData.bp_systolic,
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: true
                },
                {
                    label: 'Diastolic BP (mmHg)',
                    data: chartData.bp_diastolic,
                    borderColor: '#06b6d4',
                    backgroundColor: 'rgba(6, 182, 212, 0.1)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: true
                },
                {
                    label: 'Heart Rate (bpm)',
                    data: chartData.heart_rate,
                    borderColor: '#a855f7',
                    backgroundColor: 'rgba(168, 85, 247, 0.1)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: {
                        color: '#94a3b8',
                        font: {
                            family: 'Outfit'
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#94a3b8'
                    }
                },
                y: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#94a3b8'
                    }
                }
            }
        }
    });
}
