const fileInput = document.getElementById("resume");
const fileLabel = document.getElementById("file-label");
const jobInput = document.getElementById("job_description");
const charCount = document.getElementById("char-count");

if (fileInput) {
  fileInput.addEventListener("change", () => {
    fileLabel.textContent = fileInput.files.length ? fileInput.files[0].name : "Drop your resume here";
  });
}
if (jobInput && charCount) {
  const updateCount = () => charCount.textContent = `${jobInput.value.length.toLocaleString()} characters`;
  jobInput.addEventListener("input", updateCount);
  updateCount();
}
const results = document.getElementById("results");
if (results) results.scrollIntoView({ behavior: "smooth", block: "start" });
