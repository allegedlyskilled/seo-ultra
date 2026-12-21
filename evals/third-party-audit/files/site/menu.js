document.addEventListener("DOMContentLoaded", () => {
  const button = document.getElementById("menu");
  const nav = document.getElementById("nav");
  button.addEventListener("click", () => {
    nav.hidden = !nav.hidden;
    button.setAttribute("aria-expanded", String(!nav.hidden));
  });
});
