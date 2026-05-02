(function () {
    function wrapText(value) {
        if (!value || value.indexOf("<") !== -1) {
            return value;
        }

        return value
            .split(/\n{2,}/)
            .map(function (paragraph) {
                return "<p>" + paragraph.trim().replace(/\n/g, "<br>") + "</p>";
            })
            .join("");
    }

    document.addEventListener("DOMContentLoaded", function () {
        var textarea = document.querySelector(".document-source");
        var editor = document.querySelector(".document-editor");
        var toolbar = document.querySelector(".document-toolbar");
        var imageInput = document.querySelector(".document-image-input");
        var savedRange = null;
        if (!textarea || !editor || !toolbar) {
            return;
        }

        editor.innerHTML = wrapText(textarea.value);

        function saveSelection() {
            var selection = window.getSelection();
            if (selection && selection.rangeCount > 0) {
                savedRange = selection.getRangeAt(0);
            }
        }

        function restoreSelection() {
            if (!savedRange) {
                return;
            }

            var selection = window.getSelection();
            selection.removeAllRanges();
            selection.addRange(savedRange);
        }

        function getCsrfToken() {
            var tokenInput = textarea.form.querySelector("input[name='csrfmiddlewaretoken']");
            return tokenInput ? tokenInput.value : "";
        }

        function insertImage(url, altText) {
            restoreSelection();
            var figure = document.createElement("figure");
            var image = document.createElement("img");
            var caption = document.createElement("figcaption");

            figure.className = "inline-post-image";
            image.src = url;
            image.alt = altText || "";
            caption.textContent = altText || "Post image";
            figure.appendChild(image);
            figure.appendChild(caption);

            var selection = window.getSelection();
            if (selection && selection.rangeCount > 0) {
                var range = selection.getRangeAt(0);
                range.deleteContents();
                range.insertNode(figure);
                range.setStartAfter(figure);
                range.collapse(true);
                selection.removeAllRanges();
                selection.addRange(range);
            } else {
                editor.appendChild(figure);
            }

            sync();
        }

        toolbar.addEventListener("click", function (event) {
            var button = event.target.closest("button");
            if (!button) {
                return;
            }

            if (button.dataset.insertImage !== undefined) {
                saveSelection();
                imageInput.click();
                return;
            }

            editor.focus();
            document.execCommand(button.dataset.command, false, button.dataset.value || null);
        });

        if (imageInput) {
            imageInput.addEventListener("change", function () {
                var file = imageInput.files[0];
                if (!file) {
                    return;
                }

                var altText = window.prompt("Describe this image for screen readers:", "");
                var formData = new FormData();
                formData.append("image", file);
                formData.append("alt_text", altText || "");

                fetch(editor.dataset.imageUploadUrl, {
                    method: "POST",
                    headers: {"X-CSRFToken": getCsrfToken()},
                    body: formData,
                })
                    .then(function (response) {
                        if (!response.ok) {
                            throw new Error("Image upload failed");
                        }
                        return response.json();
                    })
                    .then(function (data) {
                        insertImage(data.url, data.alt_text);
                        imageInput.value = "";
                    })
                    .catch(function () {
                        window.alert("The image could not be added. Please try again.");
                    });
            });
        }

        function sync() {
            textarea.value = editor.innerHTML.trim();
        }

        editor.addEventListener("keyup", saveSelection);
        editor.addEventListener("mouseup", saveSelection);
        editor.addEventListener("input", sync);
        textarea.form.addEventListener("submit", sync);
    });
})();
