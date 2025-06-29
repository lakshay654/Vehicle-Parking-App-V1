/**
 * Chart utilities for Vehicle Parking App
 */

// Refresh active charts every 5 minutes
setInterval(() => {
    const refreshButtons = document.querySelectorAll('.chart-refresh-btn');
    refreshButtons.forEach(button => button.click());
}, 300000);

// Common chart colors
const chartColors = {
    blue: 'rgba(13, 110, 253, 0.7)',
    blueBorder: 'rgba(13, 110, 253, 1)',
    green: 'rgba(40, 167, 69, 0.7)',
    greenBorder: 'rgba(40, 167, 69, 1)',
    red: 'rgba(220, 53, 69, 0.7)',
    redBorder: 'rgba(220, 53, 69, 1)',
    yellow: 'rgba(255, 193, 7, 0.7)',
    yellowBorder: 'rgba(255, 193, 7, 1)',
    purple: 'rgba(111, 66, 193, 0.7)',
    purpleBorder: 'rgba(111, 66, 193, 1)',
    cyan: 'rgba(13, 202, 240, 0.7)',
    cyanBorder: 'rgba(13, 202, 240, 1)',
};

// Format currency values
function formatCurrency(value) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'Rs.',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(value);
}

// Format duration values
function formatDuration(hours) {
    if (hours < 1) {
        const minutes = Math.round(hours * 60);
        return `${minutes} min`;
    } else {
        return `${hours.toFixed(1)} hrs`;
    }
}

// Create a pie chart
function createPieChart(elementId, labels, data, title = '') {
    const ctx = document.getElementById(elementId).getContext('2d');
    return new Chart(ctx, {
        type: 'pie',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: [
                    chartColors.green,
                    chartColors.red,
                    chartColors.blue,
                    chartColors.yellow,
                    chartColors.purple,
                    chartColors.cyan
                ],
                borderColor: [
                    chartColors.greenBorder,
                    chartColors.redBorder,
                    chartColors.blueBorder,
                    chartColors.yellowBorder,
                    chartColors.purpleBorder,
                    chartColors.cyanBorder
                ],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'right',
                },
                title: {
                    display: !!title,
                    text: title
                }
            }
        }
    });
}

// Create a bar chart
function createBarChart(elementId, labels, datasets, title = '') {
    const ctx = document.getElementById(elementId).getContext('2d');
    return new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: datasets
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true
                }
            },
            plugins: {
                title: {
                    display: !!title,
                    text: title
                }
            }
        }
    });
}

// Create a line chart
function createLineChart(elementId, labels, datasets, title = '') {
    const ctx = document.getElementById(elementId).getContext('2d');
    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: datasets
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true
                }
            },
            plugins: {
                title: {
                    display: !!title,
                    text: title
                }
            }
        }
    });
}
