const canvas = document.getElementById("scene");
const ctx = canvas.getContext("2d");
const loading = document.getElementById("loading");
const statusElement = document.getElementById("status");

const initialState = {
    tx: 0, ty: 0, tz: 0,
    rx: 18, ry: -25, rz: 0,
    scale: 1
};

const state = { ...initialState };
let mesh = null;
let texturePixels = null;
let textureWidth = 0;
let textureHeight = 0;
let matrix = identityMatrix();
let updateTimer = null;
let requestCounter = 0;

function identityMatrix() {
    return [
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1]
    ];
}

function setStatus(message) {
    statusElement.textContent = message;
}

function formatControlValue(key, value) {
    if (key.startsWith("r")) return `${value < 0 ? "−" : ""}${Math.abs(value).toFixed(0)}°`;
    if (key === "scale") return Number(value).toFixed(2);
    return Number(value).toFixed(1);
}

function syncControlLabels() {
    document.querySelectorAll("[data-control]").forEach((input) => {
        const key = input.dataset.control;
        input.value = state[key];
        const output = document.querySelector(`[data-value="${key}"]`);
        if (output) output.textContent = formatControlValue(key, state[key]);
    });
}

function renderMatrix(value) {
    const body = document.getElementById("matrix-body");
    body.innerHTML = value.map((row) => {
        return `<tr>${row.map((number) => `<td>${Number(number).toFixed(3)}</td>`).join("")}</tr>`;
    }).join("");
}

function buildClientMatrix() {
    // Локальная копия матричных преобразований нужна для мгновенной
    // перерисовки сцены, без ожидания ответа сервера после каждого движения.
    const toRadians = (degrees) => degrees * Math.PI / 180;
    const rx = toRadians(state.rx);
    const ry = toRadians(state.ry);
    const rz = toRadians(state.rz);
    const cX = Math.cos(rx), sX = Math.sin(rx);
    const cY = Math.cos(ry), sY = Math.sin(ry);
    const cZ = Math.cos(rz), sZ = Math.sin(rz);
    const scale = state.scale;

    const S = [
        [scale, 0, 0, 0],
        [0, scale, 0, 0],
        [0, 0, scale, 0],
        [0, 0, 0, 1]
    ];
    const Rx = [
        [1, 0, 0, 0],
        [0, cX, -sX, 0],
        [0, sX, cX, 0],
        [0, 0, 0, 1]
    ];
    const Ry = [
        [cY, 0, sY, 0],
        [0, 1, 0, 0],
        [-sY, 0, cY, 0],
        [0, 0, 0, 1]
    ];
    const Rz = [
        [cZ, -sZ, 0, 0],
        [sZ, cZ, 0, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1]
    ];
    const T = [
        [1, 0, 0, state.tx],
        [0, 1, 0, state.ty],
        [0, 0, 1, state.tz],
        [0, 0, 0, 1]
    ];

    const multiplyMatrices = (a, b) => a.map((row, i) =>
        row.map((_, j) => row.reduce((sum, value, k) => sum + value * b[k][j], 0))
    );

    return multiplyMatrices(
        multiplyMatrices(
            multiplyMatrices(
                multiplyMatrices(T, Rz), Ry
            ), Rx
        ), S
    );
}

async function requestTransformation() {
    const currentRequest = ++requestCounter;
    try {
        const response = await fetch("/api/transform", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(state)
        });
        if (!response.ok) throw new Error("Сервер не смог вычислить матрицу.");
        const data = await response.json();
        if (currentRequest !== requestCounter) return;
        // Серверная матрица остаётся контрольным численным результатом.
        matrix = data.matrix;
        renderMatrix(matrix);
        setStatus("Матрица обновлена");
    } catch (error) {
        // Визуализация уже обновлена локально. Ошибка API не должна
        // блокировать вращение модели.
        setStatus("Модель обновлена · ошибка получения матрицы с сервера");
        console.error(error);
    }
}

function updateSceneImmediately() {
    matrix = buildClientMatrix();
    render();
    clearTimeout(updateTimer);
    updateTimer = setTimeout(requestTransformation, 120);
}

function scheduleTransformation() {
    updateSceneImmediately();
}

function multiplyPoint(point, m) {
    const [x, y, z] = point;
    const tx = m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3];
    const ty = m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3];
    const tz = m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3];
    const tw = m[3][0] * x + m[3][1] * y + m[3][2] * z + m[3][3];
    return tw !== 0 ? [tx / tw, ty / tw, tz / tw] : [tx, ty, tz];
}

function project(point, width, height) {
    const cameraDistance = 19;
    const focalLength = 790;
    const denominator = Math.max(3, cameraDistance - point[2]);
    const factor = focalLength / denominator;
    return [
        width / 2 + point[0] * factor,
        height / 2 - point[1] * factor,
        point[2]
    ];
}

function textureColor(tex) {
    if (!texturePixels || !tex) return [90, 180, 190];
    const x = Math.max(0, Math.min(textureWidth - 1, tex[0]));
    const y = Math.max(0, Math.min(textureHeight - 1, tex[1]));
    const index = (y * textureWidth + x) * 4;
    return [
        texturePixels.data[index],
        texturePixels.data[index + 1],
        texturePixels.data[index + 2]
    ];
}

function shadedColor(rgb, amount) {
    return rgb.map((value) => Math.max(0, Math.min(255, Math.round(value * amount))));
}

function faceColor(face) {
    if (face.kind === "front") {
        return shadedColor(textureColor(face.tex), 1.0);
    }
    if (face.kind === "back") {
        return [30, 48, 73];
    }
    const sideShades = {
        left: 0.48,
        right: 0.68,
        top: 0.82,
        bottom: 0.38
    };
    const shade = sideShades[face.kind] || 0.55;
    return shadedColor([93, 160, 177], shade);
}

function drawBackground(width, height) {
    const gradient = ctx.createLinearGradient(0, 0, width, height);
    gradient.addColorStop(0, "#0e1a31");
    gradient.addColorStop(1, "#0a1427");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, width, height);

    ctx.save();
    ctx.strokeStyle = "rgba(135, 164, 205, 0.075)";
    ctx.lineWidth = 1;
    const step = 36;
    for (let x = width / 2 % step; x < width; x += step) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke();
    }
    for (let y = height / 2 % step; y < height; y += step) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke();
    }
    ctx.restore();

    const glow = ctx.createRadialGradient(width / 2, height / 2, 10, width / 2, height / 2, width * 0.55);
    glow.addColorStop(0, "rgba(70, 135, 160, 0.12)");
    glow.addColorStop(1, "rgba(10, 20, 39, 0)");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, width, height);
}

function draw() {
    if (!mesh) return;

    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;

    drawBackground(width, height);

    const transformed = mesh.vertices.map((vertex) => multiplyPoint(vertex, matrix));
    const projected = transformed.map((point) => project(point, width, height));

    const sortedFaces = mesh.faces.map((face) => {
        const points = face.indices.map((index) => projected[index]);
        const averageDepth = points.reduce((sum, point) => sum + point[2], 0) / points.length;
        return { face, points, averageDepth };
    }).sort((a, b) => a.averageDepth - b.averageDepth);

    // Простая растеризация полигонов с сортировкой по глубине.
    for (const item of sortedFaces) {
        const color = faceColor(item.face);
        ctx.beginPath();
        item.points.forEach((point, index) => {
            if (index === 0) ctx.moveTo(point[0], point[1]);
            else ctx.lineTo(point[0], point[1]);
        });
        ctx.closePath();
        ctx.fillStyle = `rgb(${color[0]}, ${color[1]}, ${color[2]})`;
        ctx.fill();
        ctx.strokeStyle = item.face.kind === "front"
            ? "rgba(8, 22, 38, 0.12)"
            : "rgba(5, 12, 24, 0.28)";
        ctx.lineWidth = 0.55;
        ctx.stroke();
    }

    // Небольшая подпись сцены.
    ctx.fillStyle = "rgba(183, 203, 229, 0.55)";
    ctx.font = "11px system-ui, sans-serif";
    ctx.fillText("ПОПОВ  /  TEXT MESH", 16, 22);
}

function resizeCanvas() {
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.max(1, window.devicePixelRatio || 1);
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
}

function attachControls() {
    document.querySelectorAll("[data-control]").forEach((input) => {
        input.addEventListener("input", () => {
            const key = input.dataset.control;
            state[key] = Number(input.value);
            const output = document.querySelector(`[data-value="${key}"]`);
            if (output) output.textContent = formatControlValue(key, state[key]);
            scheduleTransformation();
        });
    });

    document.getElementById("reset").addEventListener("click", () => {
        Object.assign(state, initialState);
        syncControlLabels();
        requestTransformation();
    });
}

function attachPointerRotation() {
    let dragging = false;
    let previousX = 0;
    let previousY = 0;

    // Обычная мышь и тачпад в режиме «нажал и потянул».
    canvas.addEventListener("pointerdown", (event) => {
        if (event.pointerType === "mouse" && event.button !== 0) return;
        dragging = true;
        previousX = event.clientX;
        previousY = event.clientY;
        canvas.setPointerCapture(event.pointerId);
    });

    canvas.addEventListener("pointermove", (event) => {
        if (!dragging) return;
        const dx = event.clientX - previousX;
        const dy = event.clientY - previousY;
        previousX = event.clientX;
        previousY = event.clientY;

        state.ry += dx * 0.55;
        state.rx += dy * 0.55;
        state.rx = Math.max(-180, Math.min(180, state.rx));
        state.ry = Math.max(-180, Math.min(180, state.ry));
        syncControlLabels();
        scheduleTransformation();
    });

    const stopDragging = () => { dragging = false; };
    canvas.addEventListener("pointerup", stopDragging);
    canvas.addEventListener("pointercancel", stopDragging);
    canvas.addEventListener("lostpointercapture", stopDragging);

    // Два пальца по тачпаду обычно генерируют wheel-события в браузере.
    // Перехватываем их только над сценой и используем для вращения модели.
    canvas.addEventListener("wheel", (event) => {
        event.preventDefault();
        let dx = event.deltaX;
        let dy = event.deltaY;
        if (event.deltaMode === 1) {
            dx *= 16;
            dy *= 16;
        } else if (event.deltaMode === 2) {
            dx *= canvas.clientWidth;
            dy *= canvas.clientHeight;
        }

        state.ry += dx * 0.45;
        state.rx += dy * 0.45;
        state.rx = Math.max(-180, Math.min(180, state.rx));
        state.ry = Math.max(-180, Math.min(180, state.ry));
        syncControlLabels();
        scheduleTransformation();
    }, { passive: false });
}

async function loadApplication() {
    try {
        const response = await fetch("/api/mesh");
        if (!response.ok) throw new Error("Не удалось получить геометрию.");
        mesh = await response.json();

        document.getElementById("vertex-count").textContent = mesh.vertex_count.toLocaleString("ru-RU");
        document.getElementById("face-count").textContent = mesh.face_count.toLocaleString("ru-RU");

        const texture = new Image();
        texture.onload = () => {
            const textureCanvas = document.createElement("canvas");
            textureCanvas.width = texture.naturalWidth;
            textureCanvas.height = texture.naturalHeight;
            const textureContext = textureCanvas.getContext("2d", { willReadFrequently: true });
            textureContext.drawImage(texture, 0, 0);
            textureWidth = texture.naturalWidth;
            textureHeight = texture.naturalHeight;
            texturePixels = textureContext.getImageData(0, 0, textureWidth, textureHeight);
            loading.classList.add("hidden");
            setStatus("Геометрия загружена");
            matrix = buildClientMatrix();
            resizeCanvas();
            requestTransformation();
        };
        texture.onerror = () => {
            loading.textContent = "Не удалось загрузить текстуру";
            setStatus("Ошибка загрузки текстуры");
        };
        texture.src = mesh.texture_url;
    } catch (error) {
        loading.textContent = "Ошибка загрузки модели. Проверьте консоль.";
        setStatus("Ошибка загрузки");
        console.error(error);
    }
}

attachControls();
attachPointerRotation();
window.addEventListener("resize", resizeCanvas);
syncControlLabels();
loadApplication();
