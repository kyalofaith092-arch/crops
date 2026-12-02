const form = document.querySelector("#diagnosis-form");
const response = document.querySelector("#response");
const submitButton = document.querySelector("#submit-button");

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const text = document.querySelector("#problem").value.trim();
  const crop = document.querySelector("#crop").value || null;
  submitButton.disabled = true;
  submitButton.textContent = "Checking symptoms...";
  response.innerHTML = "";

  try {
    const result = await fetch("/api/diagnose", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, crop }),
    });

    if (!result.ok) {
      throw new Error("The server could not process the request.");
    }

    const data = await result.json();
    if (!data.diagnoses.length) {
      response.innerHTML = `<p>${escapeHtml(data.message)}</p>`;
      return;
    }

    const cropLine = data.crop
      ? `<p class="meta">Crop detected: ${escapeHtml(data.crop)}</p>`
      : `<p class="meta">No crop detected; generic and crop-specific matches were considered.</p>`;

    response.innerHTML = cropLine + data.diagnoses.map((item) => `
      <article class="diagnosis">
        <h3>${escapeHtml(item.likelihood)}: ${escapeHtml(item.name)}</h3>
        <p class="meta">${escapeHtml(item.type)} · Matched: ${item.matched_symptoms.map(escapeHtml).join(", ")}</p>
        <strong>What to do</strong>
        <ul>${item.solution.map((step) => `<li>${escapeHtml(step)}</li>`).join("")}</ul>
        <p><strong>Prevention:</strong> ${escapeHtml(item.prevention)}</p>
      </article>
    `).join("") + `
      <p class="meta">Follow pesticide and fungicide label instructions. Take a photo or sample to a local agricultural extension officer for confirmation.</p>
    `;
  } catch (error) {
    response.innerHTML = `<p class="error">${escapeHtml(error.message)}</p>`;
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Diagnose problem";
  }
});

function escapeHtml(value) {
  const element = document.createElement("div");
  element.textContent = String(value);
  return element.innerHTML;
}
