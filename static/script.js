// Client-side form validation. This is for convenience only:
// the Flask server validates everything again, because a browser can't be trusted.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".validate-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
      clearErrors(form);
      const problems = [];

      form.querySelectorAll("input, select").forEach((field) => {
        const message = checkField(field);
        if (message) {
          showError(field, message);
          problems.push(field);
        }
      });

      if (problems.length > 0) {
        event.preventDefault();       // stop the form from being sent
        problems[0].focus();          // jump to the first problem
      }
    });

    // Clear a field's error as soon as the user starts fixing it
    form.addEventListener("input", (event) => {
      const field = event.target;
      field.classList.remove("invalid");
      const next = field.parentElement.querySelector(".field-error");
      if (next) next.remove();
    });
  });
});

function checkField(field) {
  if (field.type === "radio" || field.type === "checkbox" || field.type === "submit") {
    return null;
  }
  const value = field.value.trim();
  const label = field.closest("label")
    ? field.closest("label").firstChild.textContent.trim()
    : "This field";

  if (field.required && value === "") {
    return `${label} is required.`;
  }
  if (value === "") return null;

  if (field.type === "number") {
    const num = Number(value);
    if (Number.isNaN(num)) return `${label} must be a number.`;
    if (field.min !== "" && num < Number(field.min)) {
      return `${label} must be at least ${field.min}.`;
    }
    if (field.max !== "" && num > Number(field.max)) {
      return `${label} must be ${field.max} or less.`;
    }
  }
  if (field.type === "date" && field.max && value > field.max) {
    return "Date cannot be in the future.";
  }
  return null;
}

function showError(field, message) {
  field.classList.add("invalid");
  const note = document.createElement("div");
  note.className = "field-error";
  note.textContent = message;
  field.parentElement.appendChild(note);
}

function clearErrors(form) {
  form.querySelectorAll(".field-error").forEach((el) => el.remove());
  form.querySelectorAll(".invalid").forEach((el) => el.classList.remove("invalid"));
}

// ----- "Draft email with AI" buttons on the Reorder page -----
// JavaScript only talks to OUR Flask server. Flask is the one that calls the AI service.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".supplier").forEach((section) => {
    const button = section.querySelector(".draft-btn");
    const note = section.querySelector(".draft-note");
    const draft = section.querySelector(".draft");
    const textBox = section.querySelector(".draft-text");
    const copyBtn = section.querySelector(".copy-btn");

    button.addEventListener("click", async () => {
      button.disabled = true;
      button.textContent = "Drafting...";
      note.textContent = "";

      try {
        const response = await fetch(button.dataset.url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ supplier: section.dataset.supplier }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Something went wrong.");

        textBox.value = data.email;      // value (not innerHTML) so nothing can be injected
        note.textContent = data.warning || "";
        draft.classList.remove("hidden");
      } catch (err) {
        draft.classList.add("hidden");
        note.textContent = err.message || "Could not reach the server. Please try again.";
      } finally {
        button.disabled = false;
        button.textContent = "✉ Draft email with AI";
      }
    });

    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(textBox.value);
        copyBtn.textContent = "Copied!";
      } catch {
        textBox.select();                // fallback: highlight it so the user can copy manually
        copyBtn.textContent = "Press Ctrl+C";
      }
      setTimeout(() => (copyBtn.textContent = "Copy email"), 2000);
    });
  });
});
