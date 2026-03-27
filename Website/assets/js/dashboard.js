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
  graph.forEach((item) => {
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
  updateSoilMoistureChart(latest.moisture, recommended);

  if (updateESPStatus(data.ESP_Last_Scene)) {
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
      { name: "Water Level", data: water },
    ],
    chart: {
      height: 350,
      type: "area",
      toolbar: { show: true },
    },
    markers: { size: 4 },
    colors: ["#4154f1", "#2eca6a", "#ff771d", "#0dcaf0"],
    fill: {
      type: "gradient",
      gradient: {
        shadeIntensity: 1,
        opacityFrom: 0.3,
        opacityTo: 0.4,
        stops: [0, 90, 100],
      },
    },
    dataLabels: { enabled: true },
    stroke: {
      curve: "smooth",
      width: 2,
    },
    xaxis: {
      type: "datetime",
      categories: timestamps,
    },
    tooltip: {
      x: { format: "dd/MM/yy HH:mm" },
    },
  };

  if (!summaryChart) {
    summaryChart = new ApexCharts(
      document.querySelector("#reportsChart"),
      options,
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
              callback: (value) => value + "%",
            },
          },
        },
        plugins: {
          legend: { display: false },
        },
      },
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
      type: "radialBar",
    },
    plotOptions: {
      radialBar: {
        dataLabels: {
          name: {
            show: true,
          },
          value: {
            formatter: function (val) {
              return val + "%";
            },
          },
          total: {
            show: true,
            label: "Soil Moisture",
            color: "#11225f", // 👈 This adds center text
            formatter: function () {
              return ""; // optional: you can show avg if needed
            },
          },
        },
      },
    },
    labels: ["Current Moisture", "Recommended"],
    colors: ["#0dcaf0", "#28a745"],
  };

  if (!soilChart) {
    soilChart = new ApexCharts(
      document.querySelector("#soilMoistureChart"),
      options,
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

// function formatValue(value, unit) {
//   if (unit === "m/s" || unit === "°C") {
//     return parseFloat(value).toFixed(4);
//   }
//   return value;
// }

// function updateTopCard(weatherData) {
//   const iconEl = document.getElementById("weather-icon");
//   const valueEl = document.getElementById("weather-value");
//   const labelEl = document.getElementById("weather-label");
//   const timeEl = document.getElementById("weather-time");

//   if (!weatherData) return;

//   let value =
//     weatherData?.daily?.[0] !== undefined
//       ? formatValue(weatherData.daily[0], weatherData.unit)
//       : "--";

//   iconEl.textContent = weatherData.icon;
//   valueEl.textContent = `${value}${weatherData.unit}`;
//   labelEl.textContent = weatherData.label;

//   const now = new Date();
//   timeEl.textContent = "Updated: " + now.toLocaleTimeString();
// }

// function renderActiveTab() {
//   if (!latestWeatherData) return;

//   const activeTab = document.querySelector(".nav-link.active");

//   if (!activeTab) return;

//   const target = activeTab.getAttribute("data-bs-target");

//   if (target === "#Precipitation") {
//     createWeatherCards("Precipitation", latestWeatherData.precipitation);
//     updateTopCard(latestWeatherData.precipitation);
//   }

//   if (target === "#Temperature") {
//     createWeatherCards("Temperature", latestWeatherData.temperature);
//     updateTopCard(latestWeatherData.temperature);
//   }

//   if (target === "#Wind") {
//     createWeatherCards("Wind", latestWeatherData.wind);
//     updateTopCard(latestWeatherData.wind);
//   }
// }

// function createWeatherCards(containerId, weatherData) {
//   const container = document.querySelector(`#${containerId}`);

//   container.innerHTML = "";

//   const wrapper = document.createElement("div");
//   wrapper.className =
//     "d-flex flex-nowrap overflow-auto gap-3 py-2 hide-scrollbar";

//   const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

//   weatherData.daily.forEach((value, index) => {
//     value = formatValue(value, weatherData.unit);
//     const card = document.createElement("div");
//     card.className = "card text-center flex-shrink-0 mb-0";
//     card.style.width = "120px";

//     card.innerHTML = `
//       <div class="card-body py-4">
//         <div class="fw-semibold">${days[index]}</div>
//         <div class="fs-4">${weatherData.icon}</div>
//         <div class="small">${value}${weatherData.unit}</div>
//       </div>
//     `;

//     wrapper.appendChild(card);
//   });

//   container.appendChild(wrapper);
// }

// function getTodayDate() {
//   const today = new Date();
//   return today.toLocaleDateString();
// }

// function renderIrrigationTable(data) {
//   const tbody = document.getElementById("irrigationTableBody");

//   if (!tbody) return;

//   tbody.innerHTML = "";

//   data.forEach((item) => {
//     const row = document.createElement("tr");

//     row.innerHTML = `
//       <td>${getTodayDate()}</td>
//       <td>${item.start}</td>
//       <td>${calculateDuration(item.start, item.end)}</td>
//       <td>${item.plan_name}</td>
//     `;

//     tbody.appendChild(row);
//   });
// }

// function calculateDuration(start, end) {
//   try {
//     const startTime = new Date("1970/01/01 " + start);
//     const endTime = new Date("1970/01/01 " + end);

//     const diff = (endTime - startTime) / 60000; // minutes

//     return diff > 0 ? diff + " min" : "--";
//   } catch {
//     return "--";
//   }
// }

// document.addEventListener("DOMContentLoaded", async () => {
//   fetchESPData();
//   setInterval(fetchESPData, 5000);

//   latestWeatherData = weatherDataFromServer;
//   renderActiveTab();

//   renderIrrigationTable(irrigationDataFromServer);
//   // renderRulesTable(rulesDataFromServer);

//   // Tab switching
//   document.querySelectorAll('[data-bs-toggle="tab"]').forEach((tab) => {
//     tab.addEventListener("shown.bs.tab", function () {
//       renderActiveTab();
//     });
//   });
// });
// ================= GLOBAL STATE =================
let groupedData = {};
let selectedDay = null;
let selectedTab = "Temperature";
let chartInstance = null;

// ================= ICON =================
function getWeatherIcon(code) {
  const map = {
    "01d": "☀️", "01n": "🌙",
    "02d": "⛅", "02n": "☁️",
    "03d": "☁️", "04d": "☁️",
    "09d": "🌧️", "10d": "🌦️",
    "11d": "⛈️", "13d": "❄️",
    "50d": "🌫️",
  };
  return map[code] || "☁️";
}

// ================= WAIT =================
function waitForWeatherData() {
  return new Promise((resolve) => {
    const check = setInterval(() => {
      if (weatherDataFromServer?.list) {
        clearInterval(check);
        resolve();
      }
    }, 200);
  });
}

// ================= TRANSFORM =================
function transformWeatherData(apiData) {
  const map = {};

  apiData.list.forEach((item) => {
    const date = item.dt_txt.split(" ")[0];

    if (!map[date]) map[date] = [];

    map[date].push({
      time: item.dt_txt,
      timestamp: new Date(item.dt_txt).getTime(),
      temp: item.main.temp,
      wind: item.wind.speed,
      precipitation: item.pop,
      icon: item.weather?.[0]?.icon,
      description: item.weather?.[0]?.description
    });
  });

  Object.keys(map).forEach(day => {
    map[day].sort((a, b) => a.timestamp - b.timestamp);
  });

  return map;
}

// ================= TODAY =================
function getTodayKey(data) {
  const today = new Date().toISOString().split("T")[0];
  return data[today] ? today : Object.keys(data)[0];
}

// ================= CREATE DAY CARD SECTION =================
function ensureDayCardsSection() {
  let section = document.getElementById("dayCardsSection");

  if (!section) {
    const weatherCard = document.getElementById("weather");

    section = document.createElement("div");
    section.id = "dayCardsSection";

    section.innerHTML = `
      <div class="row mt-3">
        <div class="col-xl-12">
          <div class="card p-2 ">
            <div class="card-body p-2 m-2">
              <div class="p-2 m-2"id="globalDayCards"></div>
            </div>
          </div>
        </div>
      </div>
    `;

    weatherCard.querySelector(".card-body").appendChild(section);
  }

  return document.getElementById("globalDayCards");
}

// ================= DAY CARDS =================
function renderDayCards() {
  const container = ensureDayCardsSection();
  container.innerHTML = "";

  const isMobile = window.innerWidth < 768;

  Object.assign(container.style, {
    display: "flex",
    gap: "12px",
    padding: "10px 0",
    transition: "all 0.3s ease"
  });

  if (isMobile) {
    container.style.overflowX = "auto";
    container.style.flexWrap = "nowrap";
    container.style.justifyContent = "flex-start";
  } else {
    container.style.overflowX = "hidden";
    container.style.flexWrap = "nowrap";
    container.style.justifyContent = "space-between";
  }

  const totalDays = Object.keys(groupedData).length;

  Object.keys(groupedData).forEach((day) => {
    const latest = groupedData[day].slice(-1)[0];

    let value = "";
    if (selectedTab === "Temperature") value = latest.temp.toFixed(1) + "°C";
    if (selectedTab === "Wind") value = latest.wind.toFixed(1) + " m/s";
    if (selectedTab === "Precipitation")
      value = (latest.precipitation * 100).toFixed(0) + "%";

    const card = document.createElement("div");

    const width = isMobile
      ? "130px"
      : `calc(${100 / totalDays}% - 10px)`;

    Object.assign(card.style, {
      width: width,
      minWidth: isMobile ? "130px" : "auto",
      flexShrink: "0",
      cursor: "pointer",
      borderRadius: "14px",
      padding: "14px",
      textAlign: "center",
      background: "#fff",
      border: "1px solid #eee",
      boxShadow: "0 4px 12px rgba(0,0,0,0.08)",
      transition: "all 0.25s ease"
    });

    if (day === selectedDay) {
      card.style.border = "2px solid #007bff";
      card.style.background = "#eef6ff";
      card.style.transform = "scale(1.05)";
    }

    const label = new Date(day).toLocaleDateString("en-US", {
      weekday: "short",
    });

    card.innerHTML = `
      <div style="font-weight:600">${label}</div>
      <div style="font-size:24px;margin:8px 0">${getWeatherIcon(latest.icon)}</div>
      <div>${value}</div>
    `;

    card.onclick = () => {
      selectedDay = day;
      renderAll();
    };

    container.appendChild(card);
  });
}

// ================= GRAPH =================
function renderGraph() {
  const container = document.querySelector("#areaChart");
  const data = groupedData[selectedDay];
  if (!data) return;

  if (chartInstance) chartInstance.destroy();

  const values = data.map((d) => {
    if (selectedTab === "Temperature") return d.temp;
    if (selectedTab === "Wind") return d.wind;
    return d.precipitation * 100;
  });

  const timestamps = data.map(d => d.timestamp);

  chartInstance = new ApexCharts(container, {
    series: [{ name: selectedTab, data: values }],
    chart: {
      type: "area",
      height: 180,
      toolbar: { show: false },
      zoom: { enabled: false },
      events: {
        mouseMove: (e, ctx, config) => {
          if (config.dataPointIndex >= 0) {
            updateTopCard(data[config.dataPointIndex]);
          }
        }
      }
    },
    stroke: { curve: "smooth", width: 3 },
    fill: { type: "gradient" },
    xaxis: { type: "datetime", categories: timestamps },
    yaxis: { opposite: true },
    grid: { borderColor: "#e0e0e0" }
  });

  chartInstance.render();
}

// ================= TOP CARD =================
function updateTopCard(point) {
  const iconEl = document.getElementById("weather-icon");
  const valueEl = document.getElementById("weather-value");
  const labelEl = document.getElementById("weather-label");
  const timeEl = document.getElementById("weather-time");

  let value = "";

  if (selectedTab === "Temperature") value = point.temp.toFixed(1) + "°C";
  if (selectedTab === "Wind") value = point.wind.toFixed(1) + " m/s";
  if (selectedTab === "Precipitation")
    value = (point.precipitation * 100).toFixed(0) + "%";

  iconEl.textContent = getWeatherIcon(point.icon);
  valueEl.textContent = value;
  labelEl.textContent = `${selectedTab} • ${point.description || ""}`;

  const now = Date.now();
  const isToday = selectedDay === new Date().toISOString().split("T")[0];

  if (isToday && Math.abs(now - point.timestamp) < 2 * 60 * 60 * 1000) {
    timeEl.textContent = new Date().toLocaleTimeString();
  } else {
    timeEl.textContent = new Date(point.timestamp).toLocaleString();
  }
}

// ================= MAIN =================
function renderAll() {
  renderDayCards();
  renderGraph();

  const latest = groupedData[selectedDay]?.slice(-1)[0];
  if (latest) updateTopCard(latest);
}

// ================= INIT =================
document.addEventListener("DOMContentLoaded", async () => {
  await fetchESPData();
  await waitForWeatherData();

  groupedData = transformWeatherData(weatherDataFromServer);
  selectedDay = getTodayKey(groupedData);

  const topCard = document.querySelector("#weather-summary .card-body");

if (topCard) {
  topCard.style.minHeight = "340px";
  topCard.style.padding = "40px 20px";
}

document.getElementById("weather-icon").style.fontSize = "60px";
document.getElementById("weather-value").style.fontSize = "34px";
document.getElementById("weather-label").style.fontSize = "18px";

  renderAll();

  setInterval(async () => {
    await fetchESPData();
    groupedData = transformWeatherData(weatherDataFromServer);
    renderAll();
  }, 5000);

  document.querySelectorAll('[data-bs-toggle="tab"]').forEach((tab) => {
    tab.addEventListener("shown.bs.tab", () => {
      selectedTab = tab.textContent.trim();
      setTimeout(renderAll, 100);
    });
  });

  // 🔥 responsive re-render
  window.addEventListener("resize", renderDayCards);
});