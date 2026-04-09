(function () {
  document.addEventListener("DOMContentLoaded", function () {
    // Django admin Question form: image field input name is "image"
    const imageInput = document.querySelector('input[type="file"][name="image"]');
    if (!imageInput) return;

    // Create paste box UI
    const box = document.createElement("div");
    box.style.border = "2px dashed #6b7280";
    box.style.padding = "12px";
    box.style.borderRadius = "10px";
    box.style.marginTop = "10px";
    box.style.background = "#fff";
    box.style.cursor = "pointer";
    box.innerHTML = `
      <div style="font-weight:800;margin-bottom:6px;">Paste Screenshot Here (Ctrl+V)</div>
      <div style="color:#666;font-size:12px;">Screenshot lo → is box pe click → Ctrl+V. Image field auto fill ho jayega.</div>
      <div id="pasteStatus" style="margin-top:8px;font-size:12px;color:#111827;"></div>
    `;

    imageInput.parentElement.appendChild(box);

    const statusEl = box.querySelector("#pasteStatus");

    // Preview
    const preview = document.createElement("img");
    preview.style.maxWidth = "100%";
    preview.style.marginTop = "10px";
    preview.style.border = "1px solid #eee";
    preview.style.borderRadius = "10px";
    preview.style.display = "none";
    box.appendChild(preview);

    // Make box focusable so paste event works
    box.tabIndex = 0;
    box.addEventListener("click", () => box.focus());

    box.addEventListener("paste", (e) => {
      const items = (e.clipboardData || window.clipboardData)?.items;
      if (!items) {
        statusEl.textContent = "Clipboard items not available in this browser.";
        return;
      }

      let file = null;
      for (const it of items) {
        if (it.type && it.type.startsWith("image/")) {
          file = it.getAsFile();
          break;
        }
      }

      if (!file) {
        statusEl.textContent = "No image found in clipboard. Copy the Screenshot Then Please Try Again.";
        return;
      }

      // ✅ Put pasted image into file input (this is the key fix)
      try {
        const dt = new DataTransfer();
        dt.items.add(file);
        imageInput.files = dt.files;

        statusEl.textContent = `Image attached ✅ (${file.type}, ${Math.round(file.size/1024)} KB). Now Click On 'Save.`;

        // Show preview
        const url = URL.createObjectURL(file);
        preview.src = url;
        preview.style.display = "block";
      } catch (err) {
        console.error(err);
        statusEl.textContent = "Your browser blocked setting file input. Try Chrome/Edge.";
      }
    });
  });
})();
