// Renders the whole page at runtime. Tide times are fixed sample data for this page.
const TIDES = [
  { day: "Mon", high: ["05:12", "17:40"], low: ["11:25", "23:51"] },
  { day: "Tue", high: ["05:58", "18:24"], low: ["12:10"] },
  { day: "Wed", high: ["06:41", "19:05"], low: ["00:34", "12:52"] },
];

document.title = "Tide Table: Aldeburgh high and low tides this week";
const meta = document.createElement("meta");
meta.name = "description";
meta.content = "High and low tide times for Aldeburgh beach for the next three days, updated every morning.";
document.head.appendChild(meta);

const root = document.getElementById("root");
root.innerHTML = `
  <header><h1>Aldeburgh tide times</h1>
  <p>High and low tides for Aldeburgh beach for the next three days. Times are local (GMT/BST) and updated every morning.</p></header>
  <main><table id="tides"><thead><tr><th>Day</th><th>High</th><th>Low</th></tr></thead><tbody></tbody></table></main>
  <footer><p>Tide Table is a free page made by Aldeburgh sailing club volunteers.</p></footer>`;

const body = root.querySelector("#tides tbody");
for (const t of TIDES) {
  const row = document.createElement("tr");
  row.innerHTML = `<td>${t.day}</td><td>${t.high.join(", ")}</td><td>${t.low.join(", ")}</td>`;
  body.appendChild(row);
}
