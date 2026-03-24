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

// Weather api data 
// let latestWeatherData = null;
// async function fetchWeatherData() {
//   try {
//     const response = await fetch("/Get_Weather");
//     const data = await response.json();

//     latestWeatherData = data;

//     renderActiveTab();

//     return data; // ✅ optional

//   } catch (error) {
//     console.error("Weather fetch error:", error);
//   }
// }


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
    updateSoilMoistureChart(latest.moisture , recommended);

    if (updateESPStatus(data.ESP_Last_Scene)){
        updatePumpStatus(data.RelayLastStatus);
    }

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
                    name: {
                        show: true
                    },
                    value: {
                        formatter: function(val) {
                            return val + "%";
                        }
                    },
                    total: {
                        show: true,
                        label: "Soil Moisture",
                        color: "#11225f", // 👈 This adds center text
                        formatter: function () {
                            return ""; // optional: you can show avg if needed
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
        return true;
    } else {
        badge.className = "badge bg-danger";
        badge.innerText = "Offline";
        updatePumpStatus(-1);
        return false;
    }
}


/*  PUMP STATUS BADGE */
function updatePumpStatus(status) {
    const badge = document.getElementById("pumpBadge");
    if (status == 1) {
        badge.className = "badge bg-success";
        badge.innerText = "ON";
    } else if (status == 0) {
        badge.className = "badge bg-danger";
        badge.innerText = "OFF";
    } else {
        badge.className = "badge bg-secondary";
        badge.innerText = "Not-Reachable";
    }
}

// Weather UI update

function formatValue(value, unit) {
  if (unit === "m/s" || unit === "°C") {
    return parseFloat(value).toFixed(4);
  }
  return value;
}

function updateTopCard(weatherData) {
  const iconEl = document.getElementById("weather-icon");
  const valueEl = document.getElementById("weather-value");
  const labelEl = document.getElementById("weather-label");
  const timeEl = document.getElementById("weather-time");

  if (!weatherData) return;

  let value = weatherData?.daily?.[0] !== undefined
    ? formatValue(weatherData.daily[0], weatherData.unit)
    : "--";

  iconEl.textContent = weatherData.icon;
  valueEl.textContent = `${value}${weatherData.unit}`;
  labelEl.textContent = weatherData.label;

  const now = new Date();
  timeEl.textContent = "Updated: " + now.toLocaleTimeString();
}

function renderActiveTab() {
  if (!latestWeatherData) return;

  const activeTab = document.querySelector(".nav-link.active");

  if (!activeTab) return;

  const target = activeTab.getAttribute("data-bs-target");

  if (target === "#Precipitation") {
    createWeatherCards("Precipitation", latestWeatherData.precipitation);
    updateTopCard(latestWeatherData.precipitation);
  }

  if (target === "#Temperature") {
    createWeatherCards("Temperature", latestWeatherData.temperature); // or temperature if available
     updateTopCard(latestWeatherData.temperature);
  }

  if (target === "#Wind") {
    createWeatherCards("Wind", latestWeatherData.wind);
    updateTopCard(latestWeatherData.wind);
  }
}

function createWeatherCards(containerId, weatherData) {
  const container = document.querySelector(`#${containerId}`);

  container.innerHTML = "";

  const wrapper = document.createElement("div");
  wrapper.className = "d-flex flex-nowrap overflow-auto gap-3 py-2 hide-scrollbar";

  const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

  weatherData.daily.forEach((value, index) => {

    // ✅ NEW CLEAN LINE
    value = formatValue(value, weatherData.unit);

    const card = document.createElement("div");
    card.className = "card text-center flex-shrink-0 mb-0";
    card.style.width = "120px";

    card.innerHTML = `
      <div class="card-body py-4">
        <div class="fw-semibold">${days[index]}</div>
        <div class="fs-4">${weatherData.icon}</div>
        <div class="small">${value}${weatherData.unit}</div>
      </div>
    `;

    wrapper.appendChild(card);
  });

  container.appendChild(wrapper);
}

// function updateWeatherUI(data) {


//   // Precipitation
//   createWeatherCards("Precipitation", data.precipitation);

//   // Temperature (you can map this to temperature if needed)
//   createWeatherCards("Temperature", data.temperature);

//   // Wind
//   createWeatherCards("Wind", data.wind);

//   // Optional: Update top summary card
//   const mainCard = document.querySelector("#precipitation h3");
//   if (mainCard) {
//     mainCard.textContent = `${data.precipitation.label}: ${data.precipitation.daily[0]}${data.precipitation.unit}`;
//   }
// }

// next scheduled irrigation table update
function getTodayDate() {
  const today = new Date();

  // Format: DD/MM/YYYY (or change as needed)
  return today.toLocaleDateString();
}

function renderIrrigationTable(data) {
  const tbody = document.getElementById("irrigationTableBody");

  if (!tbody) return;

  tbody.innerHTML = "";

  data.forEach(item => {
    const row = document.createElement("tr");

    row.innerHTML = `
      <td>${getTodayDate()}</td>
      <td>${item.start}</td>
      <td>${calculateDuration(item.start, item.end)}</td>
      <td>${item.plan_name}</td>
    `;

    tbody.appendChild(row);
  });
}

// // active rules table update 
// function renderRulesTable(data) {
//   const tbody = document.getElementById("rulesTableBody");

//   if (!tbody) return;

//   tbody.innerHTML = "";

//   data.forEach((item, index) => {
//     const row = document.createElement("tr");

//     row.innerHTML = `
//       <td>${index + 1}</td>
//       <td>${item.plan_name}</td>
//       <td>${item.start}</td>
//       <td>${item.end}</td>
//       <td>${item.rules}</td>
//     `;

//     tbody.appendChild(row);
//   });
// }

// calculate duration 
function calculateDuration(start, end) {
  try {
    const startTime = new Date("1970/01/01 " + start);
    const endTime = new Date("1970/01/01 " + end);

    const diff = (endTime - startTime) / 60000; // minutes

    return diff > 0 ? diff + " min" : "--";
  } catch {
    return "--";
  }
}



document.addEventListener("DOMContentLoaded", async () => {

    fetchESPData();
    setInterval(fetchESPData, 5000); 
    
    latestWeatherData = weatherDataFromServer;
    renderActiveTab();

    renderIrrigationTable(irrigationDataFromServer);
    // renderRulesTable(rulesDataFromServer);

    // Tab switching
    document.querySelectorAll('[data-bs-toggle="tab"]').forEach(tab => {
        tab.addEventListener('shown.bs.tab', function () {
            renderActiveTab();
        });
    });

});