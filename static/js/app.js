function registerServiceWorker() {
  if (!("serviceWorker" in navigator)) {
    return;
  }

  window.addEventListener("load", function () {
    navigator.serviceWorker.register("/sw.js").catch(function () {
      // 忽略註冊失敗，主站仍可正常使用。
    });
  });
}

function setupLightbox() {
  const lightbox = document.querySelector("[data-lightbox]");
  const lightboxImage = document.querySelector("[data-lightbox-image]");

  if (!lightbox || !lightboxImage) {
    return;
  }

  document.querySelectorAll("[data-lightbox-trigger]").forEach(function (trigger) {
    trigger.addEventListener("click", function () {
      const imageSrc = trigger.getAttribute("data-image-src");
      const imageAlt = trigger.getAttribute("data-image-alt") || "圖片預覽";

      if (!imageSrc) {
        return;
      }

      lightboxImage.src = imageSrc;
      lightboxImage.alt = imageAlt;
      lightbox.hidden = false;
      document.body.style.overflow = "hidden";
    });
  });

  lightbox.querySelectorAll("[data-lightbox-close]").forEach(function (button) {
    button.addEventListener("click", closeLightbox);
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !lightbox.hidden) {
      closeLightbox();
    }
  });

  function closeLightbox() {
    lightbox.hidden = true;
    lightboxImage.removeAttribute("src");
    lightboxImage.removeAttribute("alt");
    document.body.style.overflow = "";
  }
}

function setupQuickFill() {
  document.querySelectorAll("[data-quick-fill]").forEach(function (button) {
    button.addEventListener("click", function () {
      const targetName = button.getAttribute("data-target");
      const value = button.getAttribute("data-quick-fill");
      const target = targetName ? document.querySelector('[name="' + targetName + '"]') : null;

      if (!target || !value) {
        return;
      }

      target.value = value;
      target.dispatchEvent(new Event("input", { bubbles: true }));
      target.focus();
    });
  });
}

function setupQuantityControls() {
  document.querySelectorAll("[data-quantity-change]").forEach(function (button) {
    button.addEventListener("click", function () {
      const form = button.closest("form");
      const input = form ? form.querySelector('[name="quantity"]') : null;
      const delta = Number(button.getAttribute("data-quantity-change") || 0);

      if (!input) {
        return;
      }

      const currentValue = Number(input.value || 1);
      const nextValue = Math.max(1, currentValue + delta);
      input.value = String(nextValue);
    });
  });
}

function setupOrderValidation() {
  const form = document.querySelector("[data-order-form]");

  if (!form) {
    return;
  }

  const itemInput = form.querySelector('[name="item_text"]');
  const errorElement = form.querySelector('[data-error-for="item_text"]');

  if (!itemInput) {
    return;
  }

  form.addEventListener("submit", function (event) {
    if (String(itemInput.value || "").trim()) {
      clearError();
      return;
    }

    event.preventDefault();
    showError("請填寫想吃的餐點。");
    itemInput.focus();
  });

  itemInput.addEventListener("input", function () {
    if (String(itemInput.value || "").trim()) {
      clearError();
    }
  });

  function showError(message) {
    if (errorElement) {
      errorElement.textContent = message;
    }
    itemInput.setAttribute("aria-invalid", "true");
  }

  function clearError() {
    if (errorElement) {
      errorElement.textContent = "";
    }
    itemInput.removeAttribute("aria-invalid");
  }
}

function setupImagePreview() {
  const input = document.querySelector("[data-image-preview-input]");
  const initialTarget = document.querySelector("[data-image-preview-target]");

  if (!input || !initialTarget) {
    return;
  }

  input.addEventListener("change", function () {
    const file = input.files && input.files[0];
    if (!file) {
      return;
    }

    const reader = new FileReader();
    reader.onload = function (event) {
      const result = event.target && event.target.result;
      if (!result) {
        return;
      }

      const currentTarget = document.querySelector("[data-image-preview-target]");
      if (!currentTarget) {
        return;
      }

      if (currentTarget.tagName === "IMG") {
        currentTarget.src = result;
        return;
      }

      const image = document.createElement("img");
      image.src = result;
      image.alt = "菜單預覽";
      image.className = "image-preview__img";
      image.setAttribute("data-image-preview-target", "");
      currentTarget.replaceWith(image);
    };
    reader.readAsDataURL(file);
  });
}

registerServiceWorker();
document.addEventListener("DOMContentLoaded", function () {
  setupLightbox();
  setupQuickFill();
  setupQuantityControls();
  setupOrderValidation();
  setupImagePreview();
});
