// delete workspace confirmation popup
const dialog = document.getElementById("delete-dialog");
const deleteForm = document.getElementById("delete-form");
const deleteName = document.getElementById("delete-name");

if (dialog && typeof dialog.showModal === "function") {
  document.querySelectorAll("[data-delete-workspace]").forEach(function (link) {
    link.addEventListener("click", function (event) {
      event.preventDefault();

      deleteForm.action = link.href;
      deleteName.textContent = link.dataset.name;
      dialog.showModal();
    });
  });
}
