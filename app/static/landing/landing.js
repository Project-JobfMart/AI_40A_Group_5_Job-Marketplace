// ---------- Content (edit here, or replace with data from your backend) ----------
const stats = [["2,450+","Available Jobs"],["680+","Verified Companies"],["48,000+","Active Job Seekers"],["12,300+","Successful Matches"]];
const popular = ["Python Flask","React Developer","Data Analyst","UI/UX Designer"];
const cats = [
  ["</>","Software & IT",482],["Rs","Banking & Finance",315],["Ad","Digital Marketing",240],["UX","UI/UX & Creative",164],
  ["CE","Civil Engineering",198],["+","Healthcare & NGO",142],["Ed","Education & Training",110],["Up","Sales & Operations",285]
];
const jobs = [
  {i:"LF",t:"Python Flask Developer",c:"Leapfrog Technology",l:"Kathmandu",tags:["Full-time","2-4 Years","NPR 90k-1.3L"],d:"Build scalable REST APIs with Flask, PostgreSQL, and Redis for international healthcare products.",m:92},
  {i:"FM",t:"ML & NLP Engineer",c:"Fusemachines Nepal",l:"Lalitpur",tags:["Full-time","1-2 Years","NPR 75k-1.1L"],d:"Train semantic matching and document ranking models using PyTorch and scikit-learn.",m:88},
  {i:"ES",t:"Product UI/UX Designer",c:"eSewa Pvt. Ltd.",l:"Lalitpur",tags:["Hybrid","2+ Years","NPR 80k-1.15L"],d:"Design intuitive mobile payment flows and merchant dashboards for millions of Nepali users.",m:84}
];
const companies = [["LF","Leapfrog",14],["FM","Fusemachines",9],["CF","CloudFactory",11],["F1","F1Soft",16],["VN","Verisk Nepal",7],["DZ","Daraz Nepal",12]];
const steps = {
  seeker:[["Build Your Smart Profile","Add your skills, education, experience, and upload your CV in minutes."],
          ["See AI Compatibility Scores","Inspect your 0-100% match across skills, experience, location, and preferences."],
          ["Apply & Track Progress","Submit one-click applications and follow real-time status updates from recruiters."]],
  employer:[["Post Your Job","Describe the role, required skills, and NPR salary band in a few minutes."],
            ["Rank Applicants by AI Match","Sort every applicant by compatibility score and see why they fit."],
            ["Shortlist & Hire","Message candidates, update their status, and close the role faster."]]
};

// ---------- Helpers ----------
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

// ---------- Render ----------
$("stats").innerHTML = stats.map(([n,l]) => `<div class="card stat"><b>${n}</b><span>${l}</span></div>`).join("");

$("chips").innerHTML = popular.map((p) => `<button type="button" class="chip">${esc(p)}</button>`).join(" ");

$("cats").innerHTML = cats.map(([ic,n,c]) =>
  `<a class="card cat" href="#jobs" data-q="${esc(n)}"><span class="ic">${esc(ic)}</span><div><b>${esc(n)}</b><span>${c} open jobs</span></div></a>`).join("");

$("featured").innerHTML = jobs.map((j) => `
  <article class="card job">
    <div class="job-top">
      <span class="ic">${j.i}</span>
      <div class="t"><b>${esc(j.t)}</b><small>${esc(j.c)} &bull; ${esc(j.l)}</small></div>
      <span class="match">${j.m}% Match</span>
    </div>
    <div class="tags">${j.tags.map((t) => `<span>${esc(t)}</span>`).join("")}</div>
    <p>${esc(j.d)}</p>
    <div class="job-btns"><a class="btn btn-blue" href="/login">Apply Now</a><a class="btn btn-light" href="#jobs">Details</a></div>
  </article>`).join("");

$("companyList").innerHTML = companies.map(([i,n,c]) =>
  `<div class="card co"><span class="ic">${i}</span><b>${esc(n)}</b><span>${c} open jobs</span></div>`).join("");

function showSteps(tab) {
  $("steps").innerHTML = steps[tab].map(([t,d],k) =>
    `<div class="card step" style="background:var(--soft)"><span class="ic">${k+1}</span><h3>${k+1}. ${esc(t)}</h3><p>${esc(d)}</p></div>`).join("");
}
showSteps("seeker");

// ---------- Interactions ----------
document.querySelectorAll(".tab").forEach((btn) => btn.addEventListener("click", () => {
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("on", b === btn));
  showSteps(btn.dataset.tab);
}));

// Popular chips and category cards fill the search box
document.addEventListener("click", (e) => {
  const chip = e.target.closest(".chip");
  const cat = e.target.closest(".cat");
  if (chip) { $("q").value = chip.textContent; $("q").focus(); }
  if (cat) { $("q").value = cat.dataset.q; }
});

// Search: sends the visitor to /jobs?q=...&location=... (change the URL to match your jobs route)
function goSearch(q, loc) {
  const p = new URLSearchParams();
  if (q) p.set("q", q);
  if (loc && loc !== "All Nepal") p.set("location", loc);
  window.location.href = "/jobs" + (p.toString() ? "?" + p : "");
}
$("heroSearch").addEventListener("submit", (e) => { e.preventDefault(); goSearch($("q").value.trim(), $("loc").value); });
$("navSearch").addEventListener("keydown", (e) => { if (e.key === "Enter") goSearch(e.target.value.trim()); });

// Highlight the nav link for the section being viewed
const navLinks = [...document.querySelectorAll(".links a")];
const io = new IntersectionObserver((entries) => {
  entries.forEach((en) => {
    if (en.isIntersecting) navLinks.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + en.target.id));
  });
}, { rootMargin: "-40% 0px -55% 0px" });
["top","jobs","companies","why"].forEach((id) => $(id) && io.observe($(id)));