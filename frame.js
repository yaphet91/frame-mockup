// ── Ethiopian Calendar Logic ─────────────────────────────────────────────────

const ETH_MONTHS_AM = ["","መስከረም","ጥቅምት","ኅዳር","ታኅሣሥ","ጥር","የካቲት","መጋቢት","ሚያዝያ","ግንቦት","ሰኔ","ሐምሌ","ነሐሴ","ጳጉሜ"];
const ETH_MONTHS_EN = ["","Meskerem","Tikimit","Hidar","Tahsas","Tir","Yekatit","Megabit","Miyazya","Ginbot","Sene","Hamle","Nehase","Pagume"];

// Geez numeral mapping for years (optional flair)
const GEEZ_DIGITS = ["","፩","፪","፫","፬","፭","፮","፯","፰","፱"];
const GEEZ_TENS   = ["","፲","፳","፴","፵","፶","፷","፸","፹","፺"];

function gregorianToJDN(y, m, d) {
  const a = Math.floor((14 - m) / 12);
  const y2 = y + 4800 - a;
  const m2 = m + 12 * a - 3;
  return d + Math.floor((153 * m2 + 2) / 5) + 365 * y2
       + Math.floor(y2 / 4) - Math.floor(y2 / 100)
       + Math.floor(y2 / 400) - 32045;
}

function jdnToEthiopian(jdn) {
  const r = (jdn - 1723856) % 1461;
  const n = (r % 365) + 365 * Math.floor(r / 1460);
  const year  = 4 * Math.floor((jdn - 1723856) / 1461) + Math.floor(r / 365) - Math.floor(r / 1460);
  const month = Math.floor(n / 30) + 1;
  const day   = (n % 30) + 1;
  return { year, month, day };
}

function todayEthiopian() {
  const now = new Date();
  const jdn = gregorianToJDN(now.getFullYear(), now.getMonth() + 1, now.getDate());
  return jdnToEthiopian(jdn);
}

// ── Geez day numeral (simple) ────────────────────────────────────────────────
function geezDay(n) {
  if (n <= 0 || n > 30) return String(n);
  const t = Math.floor(n / 10);
  const u = n % 10;
  return (t ? GEEZ_TENS[t] : '') + (u ? GEEZ_DIGITS[u] : (t ? '' : GEEZ_DIGITS[n] || n));
}

// ── Update display ───────────────────────────────────────────────────────────
function updateDisplay() {
  const eth = todayEthiopian();

  // Amharic label
  document.getElementById('dateAmharic').textContent =
    `${ETH_MONTHS_AM[eth.month]} ${geezDay(eth.day)}`;

  // English label
  document.getElementById('dateEnglish').textContent =
    `${ETH_MONTHS_EN[eth.month]} ${eth.day}, ${eth.year} E.C.`;

  // Month strip
  const strip = document.getElementById('monthStrip');
  strip.innerHTML = '';
  for (let i = 1; i <= 13; i++) {
    const chip = document.createElement('span');
    chip.className = 'month-chip' + (i === eth.month ? ' active' : '');
    chip.textContent = ETH_MONTHS_AM[i];
    strip.appendChild(chip);
  }

  // Change photo hue based on month
  const hues = [30, 200, 140, 260, 180, 300, 60, 90, 220, 350, 270, 45, 15];
  const h = hues[(eth.month - 1) % hues.length];
  const layer = document.getElementById('photoLayer');
  layer.style.background = `
    radial-gradient(ellipse at 30% 40%, hsl(${h+180},50%,25%) 0%, transparent 50%),
    radial-gradient(ellipse at 70% 60%, hsl(${h},40%,15%) 0%, transparent 50%),
    linear-gradient(180deg,
      hsl(${h+200},60%,8%) 0%,
      hsl(${h+160},50%,18%) 25%,
      hsl(${h+20},65%,45%) 50%,
      hsl(${h},60%,25%) 70%,
      hsl(0,0%,5%) 100%
    )`;
}

// ── Countdown to midnight ────────────────────────────────────────────────────
function updateCountdown() {
  const now = new Date();
  const midnight = new Date(now);
  midnight.setHours(24, 0, 0, 0);
  const diff = midnight - now;

  const hh = String(Math.floor(diff / 3600000)).padStart(2, '0');
  const mm = String(Math.floor((diff % 3600000) / 60000)).padStart(2, '0');
  const ss = String(Math.floor((diff % 60000) / 1000)).padStart(2, '0');

  document.getElementById('countdown').textContent = `${hh}:${mm}:${ss}`;
}

// ── Init ─────────────────────────────────────────────────────────────────────
updateDisplay();
updateCountdown();
setInterval(updateCountdown, 1000);
setInterval(updateDisplay, 60000); // re-check every minute (catches midnight)