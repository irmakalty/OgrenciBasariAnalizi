// Dashboard grafikleri (Chart.js). Veriler VERI değişkeninden gelir.
Chart.defaults.font.family = "Inter, system-ui, sans-serif";
Chart.defaults.color = "#64748B";
Chart.defaults.plugins.legend.labels.usePointStyle = true;

const RENK = {
    lacivert: "#1E3A8A", mavi: "#2563EB", acikMavi: "#93C5FD",
    yesil: "#10B981", sari: "#F59E0B", kirmizi: "#EF4444", kenar: "#E2E8F0"
};
const HARF_RENK = {
    AA: "#047857", BA: "#10B981", BB: "#34D399", CB: "#2563EB", CC: "#60A5FA",
    DC: "#F59E0B", DD: "#FBBF24", FF: "#EF4444", DZ: "#991B1B"
};
const izgara = { color: "#EEF2F7" };

function maviTonlari(n) {
    // Koyu laciverten açık maviye giden renk dizisi (sıralamayı vurgular)
    const bas = [30, 58, 138], son = [147, 197, 253];
    return Array.from({ length: n }, (_, i) => {
        const t = n > 1 ? i / (n - 1) : 0;
        const c = bas.map((b, k) => Math.round(b + (son[k] - b) * t));
        return `rgb(${c.join(",")})`;
    });
}

// 1) Çubuk grafik: bölümlere / derslere göre ANO
new Chart(document.getElementById("grafikBolum"), {
    type: "bar",
    data: {
        labels: VERI.bolum.etiketler,
        datasets: [{ label: "Ortalama ANO", data: VERI.bolum.degerler,
                     backgroundColor: maviTonlari(VERI.bolum.degerler.length),
                     borderRadius: 6, maxBarThickness: 42 }]
    },
    options: {
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
            y: { min: 0, max: 4, ticks: { stepSize: 0.5 }, grid: izgara },
            x: { grid: { display: false }, ticks: { maxRotation: 35, minRotation: 25 } }
        }
    }
});

// 2) Halka grafik: harf notu dağılımı
new Chart(document.getElementById("grafikHarf"), {
    type: "doughnut",
    data: {
        labels: VERI.harf.etiketler,
        datasets: [{ data: VERI.harf.degerler,
                     backgroundColor: VERI.harf.etiketler.map(h => HARF_RENK[h]),
                     borderColor: "#fff", borderWidth: 2 }]
    },
    options: {
        maintainAspectRatio: false, cutout: "58%",
        plugins: {
            legend: { position: "right" },
            tooltip: { callbacks: { label: c => {
                const toplam = c.dataset.data.reduce((a, b) => a + b, 0);
                return ` ${c.label}: ${c.raw} (%${(100 * c.raw / toplam).toFixed(1)})`;
            } } }
        }
    }
});

// 3) Çizgi grafik: dönemlere göre ortalama ve geçme oranı
new Chart(document.getElementById("grafikTrend"), {
    type: "line",
    data: {
        labels: VERI.trend.etiketler,
        datasets: [
            { label: "Not ortalaması", data: VERI.trend.ortalama, borderColor: RENK.mavi,
              backgroundColor: "rgba(37,99,235,.12)", fill: true, tension: .35, pointRadius: 4 },
            { label: "Geçme oranı (%)", data: VERI.trend.gecme, borderColor: RENK.yesil,
              backgroundColor: RENK.yesil, tension: .35, pointRadius: 4 }
        ]
    },
    options: {
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: { legend: { position: "bottom" } },
        scales: { y: { min: 40, max: 100, grid: izgara }, x: { grid: { display: false } } }
    }
});

// 4) Dağılım grafiği: vize - final
new Chart(document.getElementById("grafikDagilim"), {
    type: "scatter",
    data: {
        datasets: [
            { label: "Geçti", data: VERI.dagilim.gecti, backgroundColor: "rgba(16,185,129,.45)", pointRadius: 3 },
            { label: "Kaldı", data: VERI.dagilim.kaldi, backgroundColor: "rgba(239,68,68,.55)", pointRadius: 3 }
        ]
    },
    options: {
        maintainAspectRatio: false,
        plugins: {
            legend: { position: "bottom" },
            tooltip: { callbacks: { label: c => ` Vize: ${c.raw.x}  Final: ${c.raw.y}` } }
        },
        scales: {
            x: { min: 0, max: 100, title: { display: true, text: "Vize notu" }, grid: izgara },
            y: { min: 0, max: 100, title: { display: true, text: "Final notu" }, grid: izgara }
        }
    }
});

// 5) Yatay çubuk: ortalaması en düşük 10 ders
new Chart(document.getElementById("grafikZor"), {
    type: "bar",
    data: {
        labels: VERI.zor.etiketler,
        datasets: [{ label: "Not ortalaması", data: VERI.zor.ortalama,
                     backgroundColor: VERI.zor.ortalama.map(o => o < 60 ? RENK.kirmizi : RENK.sari),
                     borderRadius: 6, maxBarThickness: 26 }]
    },
    options: {
        indexAxis: "y", maintainAspectRatio: false,
        plugins: {
            legend: { display: false },
            tooltip: { callbacks: { afterLabel: c => ` Geçme oranı: %${VERI.zor.gecme[c.dataIndex]}` } }
        },
        scales: { x: { min: 0, max: 100, grid: izgara }, y: { grid: { display: false } } }
    }
});
