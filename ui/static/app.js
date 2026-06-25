function navigateDate(event) {
  event.preventDefault();
  const input = document.getElementById("snapshot_date");
  if (input && input.value) {
    window.location.href = "/date/" + input.value;
  }
  return false;
}
