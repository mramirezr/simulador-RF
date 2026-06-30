const LERMA_VIEW = {
  center: [19.287, -99.513],
  zoom: 13,
};

const map = L.map("map", {
  zoomControl: true,
}).setView(LERMA_VIEW.center, 11);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);

function refreshMapSize() {
  window.requestAnimationFrame(() => {
    map.invalidateSize();
    window.setTimeout(() => map.invalidateSize(), 120);
  });
}

const infoCard = document.getElementById("info-card");
const linkCard = document.getElementById("link-card");
const nodeSummaryCard = document.getElementById("node-summary-card");
const linkSummaryCard = document.getElementById("link-summary-card");
const form = document.getElementById("simulation-form");
const simulationSubmitButton = form.querySelector('button[type="submit"]');
const simulationStatus = document.getElementById("simulation-status");
const progressWrapper = document.getElementById("progress-wrapper");
const progressLabel = document.getElementById("progress-label");
const progressPercent = document.getElementById("progress-percent");
const progressBar = document.getElementById("progress-bar");
const nodeTabs = document.getElementById("node-tabs");
const nodeEditor = document.getElementById("node-editor");
const nodeCreatePanel = document.getElementById("node-create-panel");
const newNodeNameInput = document.getElementById("new-node-name");
const newNodeRoleInput = document.getElementById("new-node-role");
const newNodeLatInput = document.getElementById("new-node-lat");
const newNodeLonInput = document.getElementById("new-node-lon");
const createNodeButton = document.getElementById("create-node-button");
const cancelNodeButton = document.getElementById("cancel-node-button");
const centerLermaButton = document.getElementById("center-lerma-button");
const inspectorTabs = Array.from(document.querySelectorAll(".inspector-tab"));
const inspectorPanes = Array.from(document.querySelectorAll(".inspector-pane"));
const profileTxNode = document.getElementById("profile-tx-node");
const profileRxNode = document.getElementById("profile-rx-node");
const profileRunButton = document.getElementById("profile-run-button");
const profileSummary = document.getElementById("profile-summary");
const profileChart = document.getElementById("profile-chart");
const loraSummary = document.getElementById("lora-summary");

const coverageColors = {
  excelente: "rgba(0, 176, 255, 0.84)",
  buena: "rgba(0, 190, 105, 0.78)",
  "débil": "rgba(255, 185, 36, 0.72)",
  fuera: "rgba(199, 47, 47, 0.64)",
};

const nodeRolePresets = {
  "Base / nodo principal": {
    tx_power_dbm: 20,
    tx_gain_dbi: 8,
    rx_gain_dbi: 8,
    cable_loss_db: 1,
    antenna_height_m: 10,
    environment: "suburbano",
  },
  "Base / nodo backbone": {
    tx_power_dbm: 20,
    tx_gain_dbi: 8,
    rx_gain_dbi: 8,
    cable_loss_db: 1,
    antenna_height_m: 10,
    environment: "suburbano",
  },
  Abonado: {
    tx_power_dbm: 20,
    tx_gain_dbi: 2,
    rx_gain_dbi: 2,
    cable_loss_db: 1,
    antenna_height_m: 2,
    environment: "rural",
  },
};

let nodesLayer;
let coverageLayer;
let linksLayer;
let currentNodes = [];
let activeNodeIndex = 0;
let progressTimer;
let activeNodeDrag = null;
let simulationRequestController = null;
let simulationRequestId = 0;

const loraSnrLimits = {
  6: -5,
  7: -7.5,
  8: -10,
  9: -12.5,
  10: -15,
  11: -17.5,
  12: -20,
};

function roleMarkerColor(role) {
  if (role === "Base / nodo principal") {
    return "#8b2635";
  }
  if (role === "Base / nodo backbone") {
    return "#365f7a";
  }
  return "#4d7a32";
}

function roleMarkerRadius(role) {
  if (role === "Base / nodo principal") {
    return 10;
  }
  if (role === "Base / nodo backbone") {
    return 9;
  }
  return 7;
}

function nodeLatLng(feature) {
  const [lon, lat] = feature.geometry.coordinates;
  return L.latLng(lat, lon);
}

function formatNodeCoordinates(latlng) {
  return `${latlng.lat.toFixed(6)}, ${latlng.lng.toFixed(6)}`;
}

function formatBooleanState(value, trueLabel = "Sí", falseLabel = "No") {
  if (value === null || value === undefined) {
    return "No calculado";
  }
  return value ? trueLabel : falseLabel;
}

function buildNodePopup(feature) {
  const props = feature.properties || {};
  const [lon, lat] = feature.geometry.coordinates;
  return `
    <strong>${props.name || "Nodo"}</strong><br>
    Rol: ${props.role || "-"}<br>
    Lat: ${lat.toFixed(6)}<br>
    Lon: ${lon.toFixed(6)}<br>
    Tipo visual: ${props.role === "Abonado" ? "nodo de acceso" : "nodo base"}<br>
    Ganancia TX: ${props.tx_gain_dbi} dBi<br>
    Altura: ${props.antenna_height_m} m
  `;
}

function createNodeMarker(feature, latlng) {
  const role = feature.properties.role;
  const radius = roleMarkerRadius(role);
  const color = roleMarkerColor(role);
  const marker = L.marker(latlng, {
    interactive: true,
    keyboard: true,
    riseOnHover: true,
    icon: L.divIcon({
      className: "node-marker",
      iconSize: [46, 46],
      iconAnchor: [23, 23],
      html: `
        <span class="node-marker-hit">
          <span
            class="node-marker-dot"
            style="--node-color: ${color}; --node-size: ${radius * 2}px;"
          ></span>
        </span>
      `,
    }),
  });
  marker.bindPopup(buildNodePopup(feature));
  marker.bindTooltip(
    `${feature.properties.name}<br><span class="node-tooltip-note">Arrastra para mover</span>`,
    {
      direction: "top",
      opacity: 0.96,
      sticky: true,
    },
  );
  marker.feature = feature;
  return marker;
}

function updateNodeEditorCoordinates(index, latlng) {
  if (index !== activeNodeIndex) {
    return;
  }
  const latInput = nodeEditor.querySelector('[data-node-field="lat"]');
  const lonInput = nodeEditor.querySelector('[data-node-field="lon"]');
  if (latInput) {
    latInput.value = latlng.lat.toFixed(6);
  }
  if (lonInput) {
    lonInput.value = latlng.lng.toFixed(6);
  }
}

function updateInfoCard(properties) {
  activateInspectorPanel("point-panel");
  infoCard.innerHTML = `
    <h2>Detalle del punto</h2>
    <div class="info-grid">
      <div><strong>Latitud</strong><br>${properties.center_lat}</div>
      <div><strong>Longitud</strong><br>${properties.center_lon}</div>
      <div><strong>Altitud</strong><br>${properties.receiver_elevation_m} m</div>
      <div><strong>Pr</strong><br>${properties.pr_dbm} dBm</div>
      <div><strong>Margen</strong><br>${properties.link_margin_db} dB</div>
      <div><strong>Nodo dominante</strong><br>${properties.best_node}</div>
      <div><strong>Distancia</strong><br>${properties.distance_m} m</div>
      <div><strong>LOS</strong><br>${formatBooleanState(properties.los)}</div>
      <div><strong>Fresnel</strong><br>${formatBooleanState(properties.fresnel_clearance, "Libre", "Obstruida")}</div>
      <div><strong>Pérdida terreno</strong><br>${properties.terrain_loss_db} dB</div>
      <div><strong>Pérdida propagación</strong><br>${properties.path_loss_db} dB</div>
      <div><strong>Cobertura</strong><br>${properties.coverage_class}</div>
    </div>
  `;
}

function updateLinkCard(properties) {
  activateInspectorPanel("link-panel");
  linkCard.innerHTML = `
    <h2>Estado del enlace</h2>
    <div class="info-grid">
      <div><strong>Enlace</strong><br>${properties.link_name}</div>
      <div><strong>Estado</strong><br>${properties.status}</div>
      <div><strong>Pr</strong><br>${properties.pr_dbm} dBm</div>
      <div><strong>Margen</strong><br>${properties.link_margin_db} dB</div>
      <div><strong>Distancia</strong><br>${properties.distance_m} m</div>
      <div><strong>LOS</strong><br>${formatBooleanState(properties.los)}</div>
      <div><strong>Fresnel</strong><br>${formatBooleanState(properties.fresnel_clearance, "Libre", "Obstruida")}</div>
      <div><strong>Pérdida trayecto</strong><br>${properties.path_loss_db} dB</div>
      <div><strong>Pérdida terreno</strong><br>${properties.terrain_loss_db} dB</div>
    </div>
  `;
}

function renderNodeSummary(features) {
  activateInspectorPanel("nodes-panel", false);
  if (!features.length) {
    nodeSummaryCard.innerHTML = `
      <h2>Estado de nodos</h2>
      <p>No hay nodos analizados en esta simulación.</p>
    `;
    return;
  }

  const rows = features
    .map((feature) => {
      const props = feature.properties;
      const powerText = props.pr_dbm == null ? "-" : `${props.pr_dbm} dBm`;
      const bestNodeText = props.best_node || "-";
      const distanceText = props.distance_m == null ? "-" : `${props.distance_m} m`;
      return `
        <div>
          <strong>${props.node_name}</strong><br>
          Rol: ${props.role}<br>
          Estado: ${props.status}<br>
          Nodo dominante: ${bestNodeText}<br>
          Pr: ${powerText}<br>
          Margen: ${props.link_margin_db == null ? "-" : `${props.link_margin_db} dB`}<br>
          Distancia: ${distanceText}
        </div>
      `;
    })
    .join("");

  nodeSummaryCard.innerHTML = `
    <h2>Estado de nodos</h2>
    <div class="info-grid">
      ${rows}
    </div>
  `;
}

function renderLinkSummary(features) {
  activateInspectorPanel("links-panel", false);
  if (!features.length) {
    linkSummaryCard.innerHTML = `
      <h2>Resumen de enlaces</h2>
      <p>No hay enlaces calculados con los nodos actuales.</p>
    `;
    return;
  }

  const rows = features
    .map((feature) => {
      const props = feature.properties;
      return `
        <div>
          <strong>${props.link_name}</strong><br>
          Tipo: ${props.link_type}<br>
          Estado: ${props.status}<br>
          Pr: ${props.pr_dbm} dBm<br>
          Margen: ${props.link_margin_db} dB<br>
          Distancia: ${props.distance_m} m
        </div>
      `;
    })
    .join("");

  linkSummaryCard.innerHTML = `
    <h2>Resumen de enlaces</h2>
    <div class="info-grid">
      ${rows}
    </div>
  `;
}

function updateEffectiveRadius() {
  const gridResolution = Number(form.elements.grid_resolution_m.value || 0);
  const gridRadius = Number(form.elements.grid_radius_cells.value || 0);
  const radiusKm = (gridResolution * gridRadius) / 1000;
  form.elements.max_radius_km.value = radiusKm.toFixed(2);
}

function activateInspectorPanel(targetId, force = true) {
  if (!force) {
    const activePane = document.querySelector(".inspector-pane.active");
    if (activePane && activePane.id !== targetId) {
      return;
    }
  }

  inspectorTabs.forEach((button) => {
    button.classList.toggle("active", button.dataset.panelTarget === targetId);
  });
  inspectorPanes.forEach((pane) => {
    pane.classList.toggle("active", pane.id === targetId);
  });
}

function setProgress(percent, label) {
  progressWrapper.classList.remove("hidden");
  progressBar.style.width = `${percent}%`;
  progressPercent.textContent = `${Math.round(percent)}%`;
  progressLabel.textContent = label;
}

function startProgress() {
  clearInterval(progressTimer);
  let percent = 6;
  setProgress(percent, "Preparando nodos y parámetros...");
  const stages = [
    { until: 24, label: "Construyendo grilla de análisis..." },
    { until: 48, label: "Calculando cobertura RF..." },
    { until: 68, label: "Evaluando línea de vista y Fresnel..." },
    { until: 84, label: "Calculando enlaces entre nodos..." },
    { until: 94, label: "Calculando estado individual de nodos..." },
  ];
  let stageIndex = 0;
  progressTimer = setInterval(() => {
    const stage = stages[Math.min(stageIndex, stages.length - 1)];
    if (percent < stage.until) {
      percent += 2;
      setProgress(percent, stage.label);
    } else if (stageIndex < stages.length - 1) {
      stageIndex += 1;
    }
  }, 350);
}

function finishProgress(success = true) {
  clearInterval(progressTimer);
  setProgress(100, success ? "Simulación completada." : "Simulación detenida.");
  window.setTimeout(() => {
    progressWrapper.classList.add("hidden");
  }, 700);
}

function normalizeRole(role, name = "") {
  if (role === "Base / nodo principal" || role === "Base / nodo backbone" || role === "Abonado") {
    return role;
  }
  if (typeof role === "string" && role.toLowerCase().startsWith("base")) {
    return name.toLowerCase().includes("atarasquillo") ? "Base / nodo backbone" : "Base / nodo principal";
  }
  return "Abonado";
}

function isBaseRole(role) {
  return typeof role === "string" && role.startsWith("Base");
}

function presetForRole(role) {
  return nodeRolePresets[normalizeRole(role)] || nodeRolePresets.Abonado;
}

function normalizeNodeFeature(feature, index) {
  const props = feature.properties || {};
  const role = normalizeRole(props.role, props.name || "");
  const preset = presetForRole(role);
  return {
    type: "Feature",
    properties: {
      name: props.name || `Nodo ${index + 1}`,
      role,
      tx_power_dbm: Number(props.tx_power_dbm ?? preset.tx_power_dbm),
      tx_gain_dbi: Number(props.tx_gain_dbi ?? preset.tx_gain_dbi),
      rx_gain_dbi: Number(props.rx_gain_dbi ?? preset.rx_gain_dbi),
      cable_loss_db: Number(props.cable_loss_db ?? preset.cable_loss_db),
      antenna_height_m: Number(props.antenna_height_m ?? preset.antenna_height_m),
      environment: props.environment || preset.environment,
    },
    geometry: {
      type: "Point",
      coordinates: [
        Number(feature.geometry?.coordinates?.[0] ?? -99.49),
        Number(feature.geometry?.coordinates?.[1] ?? 19.305),
      ],
    },
  };
}

function cloneNodesForPayload() {
  return currentNodes.map((feature) => ({
    type: "Feature",
    properties: { ...feature.properties },
    geometry: {
      type: "Point",
      coordinates: [...feature.geometry.coordinates],
    },
  }));
}

async function persistNodes() {
  const payload = {
    type: "FeatureCollection",
    features: cloneNodesForPayload(),
  };
  const response = await fetch("/api/nodes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.error || "No fue posible persistir los nodos.");
  }
  return result;
}

function renderNodes() {
  if (nodesLayer) {
    nodesLayer.remove();
  }

  nodesLayer = L.layerGroup();
  currentNodes.forEach((feature, index) => {
    const marker = createNodeMarker(feature, nodeLatLng(feature));
    marker.on("mousedown touchstart", (event) => {
      startNodeDrag(index, marker, event);
    });
    marker.on("click", () => {
      activeNodeIndex = index;
      hideCreateNodePanel();
      renderNodeTabs();
      renderNodeEditor();
    });
    marker.addTo(nodesLayer);
  });
  nodesLayer.addTo(map);

  refreshMapSize();
  populateProfileNodeSelectors();
}

function startNodeDrag(index, layer, event) {
  if (index < 0) {
    return;
  }
  L.DomEvent.stop(event);
  activeNodeIndex = index;
  activeNodeDrag = {
    index,
    layer,
    moved: false,
  };
  map.dragging.disable();
  if (map.tap) {
    map.tap.disable();
  }
  map.getContainer().classList.add("node-dragging");
  layer.getElement()?.classList.add("dragging");
  layer.closePopup();
  renderNodeTabs();
  renderNodeEditor();
  simulationStatus.textContent = `Moviendo ${currentNodes[index].properties.name}. Suelta el nodo para guardar y recalcular.`;

  const moveNode = (moveEvent) => {
    const latlng = moveEvent.latlng;
    activeNodeDrag.moved = true;
    layer.setLatLng(latlng);
    currentNodes[index].geometry.coordinates = [Number(latlng.lng.toFixed(6)), Number(latlng.lat.toFixed(6))];
    updateNodeEditorCoordinates(index, latlng);
    layer.setTooltipContent(
      `${currentNodes[index].properties.name}<br><span class="node-tooltip-note">${formatNodeCoordinates(latlng)}</span>`,
    );
  };

  const finishDrag = async () => {
    map.off("mousemove", moveNode);
    map.off("touchmove", moveNode);
    map.off("mouseup", finishDrag);
    map.off("touchend", finishDrag);
    map.off("touchcancel", finishDrag);
    map.dragging.enable();
    if (map.tap) {
      map.tap.enable();
    }
    map.getContainer().classList.remove("node-dragging");
    layer.getElement()?.classList.remove("dragging");
    if (!activeNodeDrag) {
      return;
    }
    const moved = activeNodeDrag.moved;
    activeNodeDrag = null;
    if (!moved) {
      layer.openPopup();
      return;
    }
    renderNodes();
    renderNodeTabs();
    renderNodeEditor();
    try {
      const saveResult = await persistNodes();
      await runSimulation();
      simulationStatus.textContent = `Nodo movido y persistido en ${saveResult.path}`;
    } catch (error) {
      simulationStatus.textContent = error.message;
    }
  };

  map.on("mousemove", moveNode);
  map.on("touchmove", moveNode);
  map.on("mouseup", finishDrag);
  map.on("touchend", finishDrag);
  map.on("touchcancel", finishDrag);
  moveNode(event);
}

function renderNodeTabs() {
  nodeTabs.innerHTML = "";

  currentNodes.forEach((feature, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `node-tab${index === activeNodeIndex ? " active" : ""}`;
    button.textContent = feature.properties.name;
    button.addEventListener("click", () => {
      activeNodeIndex = index;
      hideCreateNodePanel();
      renderNodeTabs();
      renderNodeEditor();
    });
    nodeTabs.appendChild(button);
  });

  const addButton = document.createElement("button");
  addButton.type = "button";
  addButton.className = "node-tab add";
  addButton.textContent = "+";
  addButton.title = "Agregar nodo";
  addButton.addEventListener("click", () => {
    showCreateNodePanel();
    renderNodeTabs();
  });
  nodeTabs.appendChild(addButton);
}

function getBaseNodes() {
  return currentNodes.filter((feature) => isBaseRole(feature.properties.role));
}

function populateProfileNodeSelectors() {
  const baseNodes = getBaseNodes();
  const previousTx = profileTxNode.value;
  const previousRx = profileRxNode.value;

  const options = baseNodes
    .map((feature, index) => `<option value="${feature.properties.name}">${feature.properties.name}</option>`)
    .join("");

  profileTxNode.innerHTML = options;
  profileRxNode.innerHTML = options;

  if (!baseNodes.length) {
    profileSummary.textContent = "No hay suficientes nodos base para calcular un perfil backbone.";
    profileChart.innerHTML = "";
    return;
  }

  profileTxNode.value = baseNodes.find((feature) => feature.properties.name === previousTx)?.properties.name || baseNodes[0].properties.name;
  const defaultRx = baseNodes[1]?.properties.name || baseNodes[0].properties.name;
  profileRxNode.value = baseNodes.find((feature) => feature.properties.name === previousRx)?.properties.name || defaultRx;
}

function findNodeByName(name) {
  return currentNodes.find((feature) => feature.properties.name === name);
}

function setProfileNodes(txName, rxName) {
  if (txName) {
    profileTxNode.value = txName;
  }
  if (rxName) {
    profileRxNode.value = rxName;
  }
}

function buildPolylinePath(samples, yAccessor, xScale, yScale) {
  return samples
    .map((sample, index) => {
      const command = index === 0 ? "M" : "L";
      return `${command}${xScale(sample.distance_m).toFixed(2)},${yScale(yAccessor(sample)).toFixed(2)}`;
    })
    .join(" ");
}

function renderProfileChart(result) {
  const samples = result.samples || [];
  if (!samples.length) {
    profileChart.innerHTML = "";
    return;
  }

  const width = 760;
  const height = 260;
  const padding = { top: 14, right: 18, bottom: 28, left: 40 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const maxDistance = samples[samples.length - 1].distance_m || 1;
  const minElevation = Math.min(...samples.map((sample) => Math.min(sample.elevation_m, sample.fresnel_bottom_m, sample.los_height_m)));
  const maxElevation = Math.max(...samples.map((sample) => Math.max(sample.elevation_m, sample.los_height_m)));
  const elevationPadding = Math.max((maxElevation - minElevation) * 0.08, 10);
  const yMin = minElevation - elevationPadding;
  const yMax = maxElevation + elevationPadding;
  const xScale = (distance) => padding.left + (distance / maxDistance) * plotWidth;
  const yScale = (value) => padding.top + ((yMax - value) / (yMax - yMin || 1)) * plotHeight;

  const terrainPath = buildPolylinePath(samples, (sample) => sample.elevation_m, xScale, yScale);
  const losPath = buildPolylinePath(samples, (sample) => sample.los_height_m, xScale, yScale);
  const fresnelPath = buildPolylinePath(samples, (sample) => sample.fresnel_bottom_m, xScale, yScale);

  const obstructionPoints = samples
    .filter((sample) => sample.los_blocked || sample.fresnel_blocked)
    .map(
      (sample) =>
        `<circle cx="${xScale(sample.distance_m).toFixed(2)}" cy="${yScale(sample.elevation_m).toFixed(2)}" r="3.5" fill="#c34a36" />`,
    )
    .join("");

  const terrainPolygon = [
    `M${xScale(0)},${yScale(yMin)}`,
    terrainPath.replace(/^M/, "L"),
    `L${xScale(maxDistance)},${yScale(yMin)}`,
    "Z",
  ].join(" ");

  profileChart.innerHTML = `
    <rect x="0" y="0" width="${width}" height="${height}" fill="transparent"></rect>
    <line x1="${padding.left}" y1="${padding.top}" x2="${padding.left}" y2="${height - padding.bottom}" stroke="rgba(60,60,60,0.28)" stroke-width="1" />
    <line x1="${padding.left}" y1="${height - padding.bottom}" x2="${width - padding.right}" y2="${height - padding.bottom}" stroke="rgba(60,60,60,0.28)" stroke-width="1" />
    <path d="${terrainPolygon}" fill="rgba(143, 114, 73, 0.35)"></path>
    <path d="${terrainPath}" fill="none" stroke="#7a5231" stroke-width="2.2"></path>
    <path d="${losPath}" fill="none" stroke="#245b9a" stroke-width="2"></path>
    <path d="${fresnelPath}" fill="none" stroke="#2d8a57" stroke-width="2" stroke-dasharray="6 4"></path>
    ${obstructionPoints}
    <text x="${padding.left}" y="${padding.top - 2}" font-size="12" fill="#4f5a63">Altura (m)</text>
    <text x="${width - padding.right - 84}" y="${height - 8}" font-size="12" fill="#4f5a63">Distancia (m)</text>
  `;
}

async function generateBackboneProfile() {
  const txName = profileTxNode.value;
  const rxName = profileRxNode.value;
  if (!txName || !rxName || txName === rxName) {
    profileSummary.textContent = "Selecciona dos nodos base diferentes para generar el perfil.";
    profileChart.innerHTML = "";
    return;
  }

  const txNode = findNodeByName(txName);
  const rxNode = findNodeByName(rxName);
  if (!txNode || !rxNode) {
    profileSummary.textContent = "No fue posible localizar los nodos seleccionados.";
    profileChart.innerHTML = "";
    return;
  }

  activateInspectorPanel("profile-panel");
  profileSummary.textContent = "Calculando perfil backbone con resolución adaptativa del DEM...";
  const response = await fetch("/api/profile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      tx: txNode.geometry.coordinates,
      rx: rxNode.geometry.coordinates,
      tx_height_m: txNode.properties.antenna_height_m,
      rx_height_m: rxNode.properties.antenna_height_m,
      frequency_mhz: Number(form.elements.frequency_mhz.value || 915),
    }),
  });
  const result = await response.json();
  if (!response.ok) {
    profileSummary.textContent = result.error || "No fue posible calcular el perfil backbone.";
    profileChart.innerHTML = "";
    return;
  }

  const summary = result.profile_summary || {};
  profileSummary.innerHTML = `
    <strong>${txName}</strong> a <strong>${rxName}</strong><br>
    Distancia: ${result.distance_m} m · Muestras: ${result.sample_count} · Espaciamiento: ${result.sample_spacing_m} m · DEM: ${result.dem_resolution_m} m<br>
    LOS: ${result.los ? "Sí" : "No"} · Fresnel despejada: ${result.fresnel_clearance ? "Sí" : "No"}<br>
    Clearance LOS mínimo: ${summary.min_los_clearance_m} m · Clearance Fresnel mínimo: ${summary.min_fresnel_clearance_m} m
  `;
  renderProfileChart(result);
}

function renderNodeEditor() {
  const feature = currentNodes[activeNodeIndex];
  if (!feature) {
    nodeEditor.innerHTML = "<p class='muted-note'>No hay nodos cargados.</p>";
    return;
  }

  const props = feature.properties;
  const [lon, lat] = feature.geometry.coordinates;
  const isBase = props.role.startsWith("Base");
  nodeEditor.innerHTML = `
    <div class="node-editor-card">
      <div class="node-toolbar">
        <div>
          <h3>${props.name}</h3>
          <p>${isBase ? "Participa como emisor de cobertura y enlace." : "Participa como nodo abonado y extremo de enlace."}</p>
        </div>
        ${currentNodes.length > 2 ? '<button type="button" id="remove-node-button" class="ghost-button">Eliminar</button>' : ""}
      </div>

      <label>
        Nombre
        <input type="text" data-node-field="name" value="${props.name}">
      </label>

      <label>
        Tipo de nodo
        <select data-node-field="role">
          ${["Base / nodo principal", "Base / nodo backbone", "Abonado"]
            .map((role) => `<option value="${role}" ${role === props.role ? "selected" : ""}>${role}</option>`)
            .join("")}
        </select>
      </label>

      <div class="node-grid">
        <label>
          Latitud
          <input type="number" step="0.000001" data-node-field="lat" value="${lat}">
        </label>
        <label>
          Longitud
          <input type="number" step="0.000001" data-node-field="lon" value="${lon}">
        </label>
      </div>

      <div class="node-grid">
        <label>
          Potencia TX (dBm)
          <input type="number" step="0.1" data-node-field="tx_power_dbm" value="${props.tx_power_dbm}">
        </label>
        <label>
          Ambiente
          <select data-node-field="environment">
            ${["abierto", "rural", "suburbano", "urbano", "vegetación", "urbano denso"]
              .map((environment) => `<option value="${environment}" ${environment === props.environment ? "selected" : ""}>${environment}</option>`)
              .join("")}
          </select>
        </label>
      </div>

      <div class="node-grid">
        <label>
          Ganancia TX (dBi)
          <input type="number" step="0.1" data-node-field="tx_gain_dbi" value="${props.tx_gain_dbi}">
        </label>
        <label>
          Ganancia RX (dBi)
          <input type="number" step="0.1" data-node-field="rx_gain_dbi" value="${props.rx_gain_dbi}">
        </label>
      </div>

      <div class="node-grid">
        <label>
          Altura de antena (m)
          <input type="number" step="0.1" data-node-field="antenna_height_m" value="${props.antenna_height_m}">
        </label>
        <label>
          Pérdida cable (dB)
          <input type="number" step="0.1" data-node-field="cable_loss_db" value="${props.cable_loss_db}">
        </label>
      </div>

      <div class="inline-actions">
        <button type="button" id="save-node-button" class="secondary-button">Guardar cambios del nodo y recalcular</button>
      </div>
    </div>
  `;

  nodeEditor.querySelectorAll("[data-node-field]").forEach((element) => {
    element.addEventListener("input", handleNodeFieldChange);
    element.addEventListener("change", handleNodeFieldChange);
  });

  const removeButton = document.getElementById("remove-node-button");
  if (removeButton) {
    removeButton.addEventListener("click", removeActiveNode);
  }

  const saveNodeButton = document.getElementById("save-node-button");
  if (saveNodeButton) {
    saveNodeButton.addEventListener("click", async () => {
      try {
        const saveResult = await persistNodes();
        await runSimulation();
        simulationStatus.textContent = `Nodo guardado y persistido en ${saveResult.path}`;
      } catch (error) {
        simulationStatus.textContent = error.message;
      }
    });
  }
}

function updateNodeFeature(index, updater) {
  const feature = currentNodes[index];
  if (!feature) {
    return;
  }

  updater(feature);
  renderNodes();
  renderNodeTabs();
  renderNodeEditor();
}

function handleNodeFieldChange(event) {
  const field = event.target.dataset.nodeField;
  const value = event.target.value;

  updateNodeFeature(activeNodeIndex, (feature) => {
    if (field === "lat") {
      feature.geometry.coordinates[1] = Number(value);
      return;
    }
    if (field === "lon") {
      feature.geometry.coordinates[0] = Number(value);
      return;
    }
    if (field === "role") {
      const role = normalizeRole(value, feature.properties.name);
      const preset = presetForRole(role);
      feature.properties.role = role;
      feature.properties.tx_power_dbm = preset.tx_power_dbm;
      feature.properties.tx_gain_dbi = preset.tx_gain_dbi;
      feature.properties.rx_gain_dbi = preset.rx_gain_dbi;
      feature.properties.cable_loss_db = preset.cable_loss_db;
      feature.properties.antenna_height_m = preset.antenna_height_m;
      feature.properties.environment = preset.environment;
      return;
    }
    if (["tx_power_dbm", "tx_gain_dbi", "rx_gain_dbi", "cable_loss_db", "antenna_height_m"].includes(field)) {
      feature.properties[field] = Number(value);
      return;
    }
    feature.properties[field] = value;
  });

  simulationStatus.textContent = "Cambios de nodo listos. Guarda el nodo o recalcula cobertura para actualizar resultados.";
}

async function removeActiveNode() {
  if (currentNodes.length <= 2) {
    return;
  }
  currentNodes.splice(activeNodeIndex, 1);
  activeNodeIndex = Math.max(0, activeNodeIndex - 1);
  renderNodes();
  renderNodeTabs();
  renderNodeEditor();
  try {
    const saveResult = await persistNodes();
    await runSimulation();
    simulationStatus.textContent = `Nodo eliminado y persistido en ${saveResult.path}`;
  } catch (error) {
    simulationStatus.textContent = error.message;
  }
}

function showCreateNodePanel() {
  const center = map.getCenter();
  newNodeNameInput.value = `Nodo ${currentNodes.length + 1}`;
  newNodeRoleInput.value = "Abonado";
  newNodeLatInput.value = center.lat.toFixed(6);
  newNodeLonInput.value = center.lng.toFixed(6);
  nodeCreatePanel.classList.remove("hidden");
  nodeEditor.classList.add("hidden");
}

function hideCreateNodePanel() {
  nodeCreatePanel.classList.add("hidden");
  nodeEditor.classList.remove("hidden");
}

async function createNodeFromDraft() {
  const role = normalizeRole(newNodeRoleInput.value, newNodeNameInput.value);
  const preset = presetForRole(role);
  const name = newNodeNameInput.value.trim() || `Nodo ${currentNodes.length + 1}`;
  const lat = Number(newNodeLatInput.value);
  const lon = Number(newNodeLonInput.value);

  if (Number.isNaN(lat) || Number.isNaN(lon)) {
    simulationStatus.textContent = "Latitud y longitud del nuevo nodo deben ser válidas.";
    return;
  }

  currentNodes.push({
    type: "Feature",
    properties: {
      name,
      role,
      tx_power_dbm: preset.tx_power_dbm,
      tx_gain_dbi: preset.tx_gain_dbi,
      rx_gain_dbi: preset.rx_gain_dbi,
      cable_loss_db: preset.cable_loss_db,
      antenna_height_m: preset.antenna_height_m,
      environment: preset.environment,
    },
    geometry: {
      type: "Point",
      coordinates: [lon, lat],
    },
  });

  activeNodeIndex = currentNodes.length - 1;
  hideCreateNodePanel();
  renderNodes();
  renderNodeTabs();
  renderNodeEditor();

  try {
    const saveResult = await persistNodes();
    await runSimulation();
    simulationStatus.textContent = `Nodo creado y persistido en ${saveResult.path}`;
  } catch (error) {
    simulationStatus.textContent = error.message;
  }
}

function renderCoverage(coverage) {
  if (coverageLayer) {
    coverageLayer.remove();
  }

  coverageLayer = L.geoJSON(coverage, {
    style(feature) {
      const color = coverageColors[feature.properties.coverage_class] || coverageColors.fuera;
      return {
        color,
        weight: 0.5,
        opacity: 0.35,
        fillColor: color,
        fillOpacity: 0.58,
      };
    },
    onEachFeature(feature, layer) {
      const props = feature.properties;
      layer.bindTooltip(
        `
          <strong>${props.best_node}</strong><br>
          Pr: ${props.pr_dbm} dBm<br>
          Lat: ${props.center_lat}<br>
          Lon: ${props.center_lon}<br>
          Alt: ${props.receiver_elevation_m} m
        `,
        {
          sticky: true,
          direction: "top",
          opacity: 0.95,
        },
      );
      layer.on("mouseover", () => updateInfoCard(props));
      layer.on("click", () => updateInfoCard(props));
    },
  }).addTo(map);
  refreshMapSize();
}

function linkColorFromStatus(status) {
  if (status === "operativo") {
    return "#157f3b";
  }
  if (status === "degradado") {
    return "#cc8b19";
  }
  return "#b33a2f";
}

function linkStyleFromProperties(properties) {
  const statusColor = linkColorFromStatus(properties.status);
  if (properties.link_type === "backbone") {
    return {
      color: properties.status === "sin cobertura" ? statusColor : "#2f68b1",
      weight: 4,
      opacity: 0.92,
      dashArray: properties.los ? null : "10 6",
    };
  }
  if (properties.link_type === "acceso") {
    return {
      color: properties.status === "sin cobertura" ? statusColor : "#2d8a57",
      weight: 3,
      opacity: 0.9,
      dashArray: properties.los ? "10 6" : "4 8",
    };
  }
  return {
    color: statusColor,
    weight: 3,
    opacity: 0.9,
    dashArray: properties.los ? null : "8 6",
  };
}

function renderLinks(links) {
  if (linksLayer) {
    linksLayer.remove();
  }
  linksLayer = L.geoJSON(links, {
    style(feature) {
      return linkStyleFromProperties(feature.properties);
    },
    onEachFeature(feature, layer) {
      const props = feature.properties;
      layer.bindTooltip(
        `
          <strong>${props.link_name}</strong><br>
          Tipo: ${props.link_type}<br>
          Estado: ${props.status}<br>
          Pr: ${props.pr_dbm} dBm<br>
          Margen: ${props.link_margin_db} dB<br>
          Distancia: ${props.distance_m} m
        `,
        { sticky: true, direction: "top", opacity: 0.95 },
      );
      layer.on("mouseover", () => updateLinkCard(props));
      layer.on("click", async () => {
        updateLinkCard(props);
        if (props.tx_role && props.rx_role && props.tx_role.startsWith("Base") && props.rx_role.startsWith("Base")) {
          setProfileNodes(props.tx_name, props.rx_name);
          await generateBackboneProfile();
        }
      });
    },
  }).addTo(map);

  renderLinkSummary(links.features || []);
  refreshMapSize();
}

function parseForm(formElement) {
  const formData = new FormData(formElement);
  const payload = Object.fromEntries(formData.entries());
  const numericKeys = [
    "frequency_mhz",
    "sensitivity_dbm",
    "spreading_factor",
    "bandwidth_khz",
    "noise_figure_db",
    "rx_height_m",
    "fade_margin_db",
    "grid_radius_cells",
    "max_radius_km",
    "grid_resolution_m",
  ];

  numericKeys.forEach((key) => {
    payload[key] = Number(payload[key]);
  });
  payload.nodes = cloneNodesForPayload();
  return payload;
}

function calculateLoraSensitivity() {
  const sf = Number(form.elements.spreading_factor.value || 12);
  const bandwidthKHz = Number(form.elements.bandwidth_khz.value || 125);
  const noiseFigureDb = Number(form.elements.noise_figure_db.value || 6);
  const bandwidthHz = Math.max(bandwidthKHz * 1000, 1);
  const noiseFloorDbm = -174 + 10 * Math.log10(bandwidthHz) + noiseFigureDb;
  const sensitivityDbm = noiseFloorDbm + (loraSnrLimits[sf] ?? loraSnrLimits[12]);
  form.elements.sensitivity_dbm.value = sensitivityDbm.toFixed(1);
  if (loraSummary) {
    loraSummary.textContent = `SF${sf} · BW ${bandwidthKHz} kHz · CR ${form.elements.coding_rate.value} · sensibilidad ${sensitivityDbm.toFixed(1)} dBm.`;
  }
}

function applySessionDefaults() {
  const defaults = window.APP_DEFAULTS || {};
  if (form.elements.grid_radius_cells && defaults.grid_radius_cells != null) {
    form.elements.grid_radius_cells.value = defaults.grid_radius_cells;
  }
  if (form.elements.grid_resolution_m && defaults.grid_resolution_m != null) {
    form.elements.grid_resolution_m.value = defaults.grid_resolution_m;
  }
}

async function fetchNodes() {
  const response = await fetch("/api/nodes");
  if (!response.ok) {
    throw new Error("No fue posible cargar nodos");
  }
  const geojson = await response.json();
  currentNodes = (geojson.features || []).map(normalizeNodeFeature);
  activeNodeIndex = 0;
  renderNodes();
  renderNodeTabs();
  renderNodeEditor();
}

async function runSimulation() {
  const requestId = ++simulationRequestId;
  if (simulationRequestController) {
    simulationRequestController.abort();
  }
  simulationRequestController = new AbortController();
  const { signal } = simulationRequestController;

  simulationStatus.textContent = "Simulando cobertura...";
  simulationSubmitButton.disabled = true;
  simulationSubmitButton.textContent = "Recalculando...";
  startProgress();
  try {
    const response = await fetch("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      cache: "no-store",
      signal,
      body: JSON.stringify(parseForm(form)),
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.error || "No fue posible ejecutar la simulación");
    }
    if (requestId !== simulationRequestId) {
      return;
    }
    setProgress(96, "Actualizando mapa y paneles...");
    renderCoverage(result.coverage);
    renderLinks(result.links);
    renderNodeSummary(result.node_assessments?.features || []);
    refreshMapSize();
    finishProgress(true);
    simulationStatus.textContent = `Cobertura actualizada: ${result.meta.feature_count} celdas (${result.meta.estimated_points} evaluadas), ${result.meta.link_count} enlaces y ${result.meta.node_assessment_count} nodos analizados`;
  } catch (error) {
    if (error.name === "AbortError") {
      return;
    }
    if (requestId === simulationRequestId) {
      finishProgress(false);
      simulationStatus.textContent = "La simulación falló";
    }
    throw error;
  } finally {
    if (requestId === simulationRequestId) {
      simulationRequestController = null;
      simulationSubmitButton.disabled = false;
      simulationSubmitButton.textContent = "Recalcular cobertura";
    }
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await runSimulation();
  } catch (error) {
    simulationStatus.textContent = error.message;
  }
});

form.elements.grid_resolution_m.addEventListener("input", updateEffectiveRadius);
form.elements.grid_radius_cells.addEventListener("input", updateEffectiveRadius);
["spreading_factor", "bandwidth_khz", "noise_figure_db", "coding_rate"].forEach((fieldName) => {
  form.elements[fieldName].addEventListener("input", calculateLoraSensitivity);
  form.elements[fieldName].addEventListener("change", calculateLoraSensitivity);
});
createNodeButton.addEventListener("click", createNodeFromDraft);
cancelNodeButton.addEventListener("click", () => {
  hideCreateNodePanel();
  renderNodeTabs();
  renderNodeEditor();
});
centerLermaButton.addEventListener("click", () => {
  map.setView(LERMA_VIEW.center, LERMA_VIEW.zoom, { animate: true });
  refreshMapSize();
});
profileRunButton.addEventListener("click", generateBackboneProfile);
inspectorTabs.forEach((button) => {
  button.addEventListener("click", () => activateInspectorPanel(button.dataset.panelTarget));
});
window.addEventListener("resize", refreshMapSize);
window.addEventListener("load", refreshMapSize);

(async function init() {
  applySessionDefaults();
  updateEffectiveRadius();
  calculateLoraSensitivity();
  refreshMapSize();
  if (window.DEM_WARNING) {
    simulationStatus.textContent = window.DEM_WARNING;
  }
  try {
    await fetchNodes();
    await runSimulation();
    populateProfileNodeSelectors();
    if (getBaseNodes().length >= 2) {
      await generateBackboneProfile();
    }
  } catch (error) {
    simulationStatus.textContent = error.message;
  }
  refreshMapSize();
})();
