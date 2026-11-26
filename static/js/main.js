document.addEventListener("DOMContentLoaded", () => {
  const role = document.getElementById("role");
  const company = document.getElementById("company-field");
  function toggleCompany(){ if(role && company) company.classList.toggle("hidden", role.value !== "company"); }
  if(role){ role.addEventListener("change", toggleCompany); toggleCompany(); }
  document.querySelectorAll('input[type="date"]').forEach(el => {
    const today = new Date().toISOString().slice(0,10);
    el.min = today;
  });
});
