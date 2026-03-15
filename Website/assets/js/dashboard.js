function loadSummaryChart() {
    new ApexCharts(document.querySelector("#reportsChart"), {
        series: [
            {
                name: "Temperature",
                data: [11, 11, 11, 12, 13, 15, 18, 21, 24, 26, 28, 29, 29, 29, 28, 27, 25, 23, 21, 19, 18, 17, 16, 15],
            },
            {
                name: "Humidity",
                data: [38, 36, 34, 30, 26, 22, 20, 19, 19, 19, 19, 19, 19, 20, 22, 25, 29, 33, 38, 43, 48, 52, 55, 58],
            },
        ],
        chart: {
            height: 350,
            type: "area",
            toolbar: {
                show: true,
            },
        },
        markers: {
            size: 4,
        },
        colors: ["#4154f1", "#2eca6a", "#ff771d"],
        fill: {
            type: "gradient",
            gradient: {
                shadeIntensity: 1,
                opacityFrom: 0.3,
                opacityTo: 0.4,
                stops: [0, 90, 100],
            },
        },
        dataLabels: {
            enabled: true,
        },
        stroke: {
            curve: "smooth",
            width: 2,
},
        xaxis: {
            type: "datetime",
            categories: [
                "2025-12-19T00:00:00.000Z",
                "2025-12-19T01:00:00.000Z",
                "2025-12-19T02:00:00.000Z",
                "2025-12-19T03:00:00.000Z",
                "2025-12-19T04:00:00.000Z",
                "2025-12-19T05:00:00.000Z",
                "2025-12-19T06:00:00.000Z",
                "2025-12-19T07:00:00.000Z",
                "2025-12-19T08:00:00.000Z",
                "2025-12-19T09:00:00.000Z",
                "2025-12-19T10:00:00.000Z",
                "2025-12-19T11:00:00.000Z",
                "2025-12-19T12:00:00.000Z",
                "2025-12-19T13:00:00.000Z",
                "2025-12-19T14:00:00.000Z",
                "2025-12-19T15:00:00.000Z",
                "2025-12-19T16:00:00.000Z",
                "2025-12-19T17:00:00.000Z",
                "2025-12-19T18:00:00.000Z",
                "2025-12-19T19:00:00.000Z",
                "2025-12-19T20:00:00.000Z",
                "2025-12-19T21:00:00.000Z",
                "2025-12-19T22:00:00.000Z",
                "2025-12-19T23:00:00.000Z",
            ],
        },
        tooltip: {
            x: {
                format: "dd/MM/yy HH:mm",
            },
        },
    }).render();
}

let chart = null;

function updateWaterTankChart(level) {
    if (!chart) {
        chart = new Chart(document.querySelector("#barChart"), {
            type: "bar",
            data: {
                labels: ["Current Level"],
                datasets: [
                    {
                        label: "Water Tank Level (%)",
                        data: [57],
                        backgroundColor: ["rgba(54, 162, 235, 0.2)"],
                        borderColor: ["rgb(54, 162, 235)"],
                        borderWidth: 1,
                    },
                ],
            },
            options: {
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            callback: function (value) {
                                return value + "%";
                            },
                        },
                    },
                },

                plugins: {
                    legend: { display: false },
                    datalabels: {
                        anchor: "end",
                        align: "end",
                        font: { weight: "bold" },
                        formatter: function (value) {
                            return value + "%";
                        },
                    },
                },
            },
        });
    } else {
        chart.data.datasets[0].data = [level];
        chart.update();
    }
}



// Call Functions
document.addEventListener("DOMContentLoaded", () => {
    loadSummaryChart();
    updateWaterTankChart(57);
    updateSoilMoistureChart(35);
    updateBatteryLevelChart(80);
});
