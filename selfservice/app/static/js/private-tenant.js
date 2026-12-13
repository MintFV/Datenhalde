document.addEventListener("DOMContentLoaded", function () {
  const choice = document.getElementById("identifier_choice");
  const handle = document.getElementById("handle");
  if (!choice || !handle) {
    return;
  }

  let saved = handle.value;

  function update() {
    if (choice.value === "email") {
      saved = handle.value || saved;
      handle.value = "";
      handle.disabled = true;
    } else {
      handle.disabled = false;
      if (!handle.value) {
        handle.value = saved;
      }
    }
  }

  choice.addEventListener("change", update);
  update();
});
