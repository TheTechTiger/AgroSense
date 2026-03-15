// function loadSummaryChart() {
//     new ApexCharts(document.querySelector("#reportsChart"), {
//         series: [
//             {
//                 name: "Temperature",
//                 data: [11, 11, 11, 12, 13, 15, 18, 21, 24, 26, 28, 29, 29, 29, 28, 27, 25, 23, 21, 19, 18, 17, 16, 15],
//             },
//             {
//                 name: "Humidity",
//                 data: [38, 36, 34, 30, 26, 22, 20, 19, 19, 19, 19, 19, 19, 20, 22, 25, 29, 33, 38, 43, 48, 52, 55, 58],
//             },
//         ],
//         chart: {
//             height: 350,
//             type: "area",
//             toolbar: {
//                 show: true,
//             },
//         },
//         markers: {
//             size: 4,
//         },
//         colors: ["#4154f1", "#2eca6a", "#ff771d"],
//         fill: {
//             type: "gradient",
//             gradient: {
//                 shadeIntensity: 1,
//                 opacityFrom: 0.3,
//                 opacityTo: 0.4,
//                 stops: [0, 90, 100],
//             },
//         },
//         dataLabels: {
//             enabled: true,
//         },
//         stroke: {
//             curve: "smooth",
//             width: 2,
// },
//         xaxis: {
//             type: "datetime",
//             categories: [
//                 "2025-12-19T00:00:00.000Z",
//                 "2025-12-19T01:00:00.000Z",
//                 "2025-12-19T02:00:00.000Z",
//                 "2025-12-19T03:00:00.000Z",
//                 "2025-12-19T04:00:00.000Z",
//                 "2025-12-19T05:00:00.000Z",
//                 "2025-12-19T06:00:00.000Z",
//                 "2025-12-19T07:00:00.000Z",
//                 "2025-12-19T08:00:00.000Z",
//                 "2025-12-19T09:00:00.000Z",
//                 "2025-12-19T10:00:00.000Z",
//                 "2025-12-19T11:00:00.000Z",
//                 "2025-12-19T12:00:00.000Z",
//                 "2025-12-19T13:00:00.000Z",
//                 "2025-12-19T14:00:00.000Z",
//                 "2025-12-19T15:00:00.000Z",
//                 "2025-12-19T16:00:00.000Z",
//                 "2025-12-19T17:00:00.000Z",
//                 "2025-12-19T18:00:00.000Z",
//                 "2025-12-19T19:00:00.000Z",
//                 "2025-12-19T20:00:00.000Z",
//                 "2025-12-19T21:00:00.000Z",
//                 "2025-12-19T22:00:00.000Z",
//                 "2025-12-19T23:00:00.000Z",
//             ],
//         },
//         tooltip: {
//             x: {
//                 format: "dd/MM/yy HH:mm",
//             },
//         },
//     }).render();
// }

// let chart = null;

// function updateWaterTankChart(level) {
//     if (!chart) {
//         chart = new Chart(document.querySelector("#barChart"), {
//             type: "bar",
//             data: {
//                 labels: ["Current Level"],
//                 datasets: [
//                     {
//                         label: "Water Tank Level (%)",
//                         data: [57],
//                         backgroundColor: ["rgba(54, 162, 235, 0.2)"],
//                         borderColor: ["rgb(54, 162, 235)"],
//                         borderWidth: 1,
//                     },
//                 ],
//             },
//             options: {
//                 scales: {
//                     y: {
//                         beginAtZero: true,
//                         max: 100,
//                         ticks: {
//                             callback: function (value) {
//                                 return value + "%";
//                             },
//                         },
//                     },
//                 },

//                 plugins: {
//                     legend: { display: false },
//                     datalabels: {
//                         anchor: "end",
//                         align: "end",
//                         font: { weight: "bold" },
//                         formatter: function (value) {
//                             return value + "%";
//                         },
//                     },
//                 },
//             },
//         });
//     } else {
//         chart.data.datasets[0].data = [level];
//         chart.update();
//     }
// }



// // Call Functions
// document.addEventListener("DOMContentLoaded", () => {
//     loadSummaryChart();
//     updateWaterTankChart(57);
//     updateSoilMoistureChart(35);
//     updateBatteryLevelChart(80);
// });


let waterChart = null;
let soilChart = null;
let summaryChart = null;


/* FETCH DATA FROM BACKEND*/

async function fetchESPData() {

    try {

        const response = await fetch("/Get_ESPdata");
        const data = await response.json();

        processESPData(data);

    } catch (error) {

        console.error("Error fetching ESP data:", error);

    }

}


function processESPData(data) {

    const graph = data.graph;

    const temp = [];
    const humid = [];
    const moisture = [];
    const water = [];
    const timestamps = [];

    graph.forEach(item => {

        temp.push(item.temp);
        humid.push(item.humid);
        moisture.push(item.moisture);
        water.push(item.water_level);

        timestamps.push(new Date(item.timestamp).toISOString());

    });

    /* Update main farm stats chart */

    loadSummaryChart(temp, humid, moisture, water, timestamps);

    /* Latest sensor values */

    const latest = graph[graph.length - 1];
    const recommended = data.RecMoist;

    updateWaterTankChart(latest.water_level);
    updateSoilMoistureChart(latest.moisture , );
    updateSoilMoistureChart(latest.moisture , );
    updateSoilMoistureChart(latest.moisture , recommended);

    updatePumpStatus(data.RelayLastStatus);
    updateESPStatus(data.ESP_Last_Scene);

}


/* FARM OVERVIEW CHART*/

function loadSummaryChart(temp, humid, moisture, water, timestamps) {

    const options = {

        series: [
            { name: "Temperature", data: temp },
            { name: "Humidity", data: humid },
            { name: "Soil Moisture", data: moisture },
            { name: "Water Level", data: water }
        ],

        chart: {
            height: 350,
            type: "area",
            toolbar: { show: true }
        },

        markers: { size: 4 },

        colors: ["#4154f1", "#2eca6a", "#ff771d", "#0dcaf0"],

        fill: {
            type: "gradient",
            gradient: {
                shadeIntensity: 1,
                opacityFrom: 0.3,
                opacityTo: 0.4,
                stops: [0, 90, 100]
            }
        },

        dataLabels: { enabled: true },

        stroke: {
            curve: "smooth",
            width: 2
        },

        xaxis: {
            type: "datetime",
            categories: timestamps
        },

        tooltip: {
            x: { format: "dd/MM/yy HH:mm" }
        }

    };

    if (!summaryChart) {

        summaryChart = new ApexCharts(
            document.querySelector("#reportsChart"),
            options
        );

        summaryChart.render();

    } else {

        summaryChart.updateOptions(options);

    }

}


/*  WATER TANK CHART */

function updateWaterTankChart(level) {

    if (!waterChart) {

        waterChart = new Chart(document.querySelector("#barChart"), {

            type: "bar",

            data: {
                labels: ["Current Level"],
                datasets: [
                    {
                        label: "Water Tank Level (%)",
                        data: [level],
                        backgroundColor: ["rgba(54,162,235,0.2)"],
                        borderColor: ["rgb(54,162,235)"],
                        borderWidth: 1
                    }
                ]
            },

            options: {

                scales: {

                    y: {
                        beginAtZero: true,
                        max: 100,

                        ticks: {
                            callback: value => value + "%"
                        }
                    }

                },

                plugins: {
                    legend: { display: false }
                }

            }

        });

    } else {

        waterChart.data.datasets[0].data = [level];
        waterChart.update();

    }

}


/*   SOIL MOISTURE RADIAL CHART */

function updateSoilMoistureChart(actual, recommended) {

    const options = {

        series: [actual, recommended],

        chart: {
            height: 320,
            type: "radialBar"
        },

        plotOptions: {
            radialBar: {
                dataLabels: {
                    value: {
                        formatter: function(val) {
                            return val + "%";
                        }
                    }
                }
            }
        },

        labels: ["Current Moisture", "Recommended"],

        colors: ["#0dcaf0", "#28a745"]

    };

    if (!soilChart) {

        soilChart = new ApexCharts(
            document.querySelector("#soilMoistureChart"),
            options
        );

        soilChart.render();

    } else {

        soilChart.updateSeries([actual, recommended]);

    }

}


/* ESP STATUS BADGE */

function updateESPStatus(lastSeen) {

    const badge = document.getElementById("espBadge");

    const now = new Date();
    const espTime = new Date(lastSeen);

    const diffMinutes = (now - espTime) / 60000;

    if (diffMinutes < 5) {

        badge.className = "badge bg-success";
        badge.innerText = "Online";

    } else {

        badge.className = "badge bg-danger";
        badge.innerText = "Offline";

    }

}


/*  PUMP STATUS BADGE */

function updatePumpStatus(status) {

    const badge = document.getElementById("pumpBadge");

    if (status === 1) {

        badge.className = "badge bg-success";
        badge.innerText = "ON";

    } else {

        badge.className = "badge bg-secondary";
        badge.innerText = "OFF";

    }

}



document.addEventListener("DOMContentLoaded", () => {

    fetchESPData();

    /* refresh every 60 seconds */

    setInterval(fetchESPData, 60000);

});