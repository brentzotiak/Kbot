/* Minimal async loader for the isolated pilot widget. */
(function () {
  const script = document.currentScript;
  const businessId = script && script.dataset.businessId ? script.dataset.businessId : "demo";
  const servicePrefix = script ? new URL(script.src, window.location.href).pathname.replace(/\/kbot\/widget\.js$/, "") : "";
  const root = document.createElement("section");
  root.className = "kbot-widget";
  root.innerHTML = '<form><label>Ask the business <input name="question" required></label> <label>Contact for human follow-up (optional) <input name="contact" autocomplete="email"></label> <button>Send</button></form><p aria-live="polite"></p>';
  (document.getElementById("kbot") || document.body).appendChild(root);
  const form = root.querySelector("form");
  const output = root.querySelector("p");
  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    const question = new FormData(form).get("question");
    const contact = new FormData(form).get("contact");
    output.textContent = "…";
    try {
      const response = await fetch(servicePrefix + "/kbot/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: question, contact: contact, business_id: businessId })
      });
      const result = await response.json();
      output.textContent = result.answer || "Please contact the business.";
      if (result.source) {
        const link = document.createElement("a");
        link.href = result.source;
        link.textContent = "Source";
        output.appendChild(document.createTextNode(" "));
        output.appendChild(link);
      }
      if (result.contact_url) {
        const link = document.createElement("a");
        link.href = result.contact_url;
        link.textContent = "Contact the business";
        output.appendChild(document.createTextNode(" "));
        output.appendChild(link);
      }
    } catch (_) {
      output.textContent = "I can’t reach the service right now. Please contact the business directly.";
    }
  });
})();
