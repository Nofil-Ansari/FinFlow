/**
 * FinanceFlow — Chart.js Configurations
 */

// Shared chart defaults for dark theme
const chartDefaults = {
    responsive: true,
    maintainAspectRatio: true,
    plugins: {
        legend: {
            labels: {
                color: '#9ca3af',
                font: { family: 'Inter', size: 12 },
                padding: 16,
            }
        },
        tooltip: {
            backgroundColor: '#1c3045',
            titleColor: '#ffffff',
            bodyColor: '#c5d0dc',
            borderColor: 'rgba(197, 164, 109, 0.3)',
            borderWidth: 1,
            padding: 12,
            cornerRadius: 8,
            titleFont: { family: 'Inter', weight: '600' },
            bodyFont: { family: 'Inter' },
        }
    },
    scales: {
        x: {
            grid: { color: 'rgba(197, 164, 109, 0.08)' },
            ticks: { color: '#8496a9', font: { family: 'Inter', size: 11 } },
        },
        y: {
            grid: { color: 'rgba(197, 164, 109, 0.08)' },
            ticks: { color: '#8496a9', font: { family: 'Inter', size: 11 } },
        }
    }
};

/**
 * Initialize the Income vs Expense trend line chart.
 */
function initIncomeExpenseChart(canvasId, dataUrl) {
    fetch(dataUrl)
        .then(res => res.json())
        .then(data => {
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.labels,
                    datasets: [
                        {
                            label: 'Income',
                            data: data.income,
                            borderColor: '#10b981',
                            backgroundColor: 'rgba(16, 185, 129, 0.1)',
                            fill: true,
                            tension: 0.4,
                            borderWidth: 2,
                            pointRadius: 4,
                            pointHoverRadius: 6,
                            pointBackgroundColor: '#10b981',
                        },
                        {
                            label: 'Expense',
                            data: data.expense,
                            borderColor: '#ef4444',
                            backgroundColor: 'rgba(239, 68, 68, 0.1)',
                            fill: true,
                            tension: 0.4,
                            borderWidth: 2,
                            pointRadius: 4,
                            pointHoverRadius: 6,
                            pointBackgroundColor: '#ef4444',
                        }
                    ]
                },
                options: {
                    ...chartDefaults,
                    plugins: {
                        ...chartDefaults.plugins,
                        legend: { ...chartDefaults.plugins.legend, position: 'top' }
                    }
                }
            });
        });
}

/**
 * Initialize the Spending by Category doughnut chart.
 */
function initSpendingCategoryChart(canvasId, dataUrl) {
    const colors = [
        '#c5a46d', '#38bdf8', '#10b981', '#f59e0b', '#ef4444',
        '#e2ca9e', '#64748b', '#14b8a6', '#f97316', '#a855f7'
    ];

    fetch(dataUrl)
        .then(res => res.json())
        .then(data => {
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: data.labels,
                    datasets: [{
                        data: data.data,
                        backgroundColor: colors.slice(0, data.labels.length),
                        borderColor: '#101c2c',
                        borderWidth: 3,
                        hoverOffset: 8,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    cutout: '65%',
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: {
                                color: '#9ca3af',
                                font: { family: 'Inter', size: 11 },
                                padding: 12,
                                usePointStyle: true,
                                pointStyleWidth: 8,
                            }
                        },
                        tooltip: chartDefaults.plugins.tooltip,
                    }
                }
            });
        });
}

// Sync Chart.js defaults and active charts on theme changes
window.addEventListener('themechange', (e) => {
    const isLight = e.detail && e.detail.theme === 'light';
    const textColor = isLight ? '#3b4e63' : '#8496a9';
    const gridColor = isLight ? 'rgba(16, 28, 44, 0.08)' : 'rgba(197, 164, 109, 0.08)';
    const tooltipBg = isLight ? '#ffffff' : '#1c3045';
    const tooltipTitle = isLight ? '#101c2c' : '#ffffff';
    const tooltipBody = isLight ? '#3b4e63' : '#c5d0dc';
    const tooltipBorder = isLight ? 'rgba(184, 147, 84, 0.3)' : 'rgba(197, 164, 109, 0.3)';

    // Update shared defaults
    chartDefaults.plugins.legend.labels.color = textColor;
    chartDefaults.plugins.tooltip.backgroundColor = tooltipBg;
    chartDefaults.plugins.tooltip.titleColor = tooltipTitle;
    chartDefaults.plugins.tooltip.bodyColor = tooltipBody;
    chartDefaults.plugins.tooltip.borderColor = tooltipBorder;
    chartDefaults.scales.x.grid.color = gridColor;
    chartDefaults.scales.x.ticks.color = textColor;
    chartDefaults.scales.y.grid.color = gridColor;
    chartDefaults.scales.y.ticks.color = textColor;

    // Refresh any active Chart instances
    if (window.Chart && Chart.instances) {
        Object.values(Chart.instances).forEach(chart => {
            if (chart.options.scales && chart.options.scales.x) {
                chart.options.scales.x.grid.color = gridColor;
                chart.options.scales.x.ticks.color = textColor;
            }
            if (chart.options.scales && chart.options.scales.y) {
                chart.options.scales.y.grid.color = gridColor;
                chart.options.scales.y.ticks.color = textColor;
            }
            if (chart.options.plugins && chart.options.plugins.legend && chart.options.plugins.legend.labels) {
                chart.options.plugins.legend.labels.color = textColor;
            }
            chart.update();
        });
    }
});
