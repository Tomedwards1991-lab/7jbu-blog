(function () {
    function wrapPlainText(value) {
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

    function createButton(label, title, command, value) {
        var button = document.createElement("button");
        button.type = "button";
        button.textContent = label;
        button.title = title;
        button.addEventListener("click", function () {
            document.execCommand(command, false, value || null);
        });
        return button;
    }

    document.addEventListener("DOMContentLoaded", function () {
        var textarea = document.getElementById("id_body");
        if (!textarea) {
            return;
        }

        var toolbar = document.createElement("div");
        toolbar.className = "rich-editor-toolbar";
        toolbar.appendChild(createButton("B", "Bold", "bold"));
        toolbar.appendChild(createButton("U", "Underline", "underline"));
        toolbar.appendChild(createButton("P", "Paragraph", "formatBlock", "p"));

        var editor = document.createElement("div");
        editor.className = "rich-editor-surface";
        editor.contentEditable = "true";
        editor.innerHTML = wrapPlainText(textarea.value);
        textarea.classList.add("rich-editor-source");

        textarea.parentNode.insertBefore(toolbar, textarea);
        textarea.parentNode.insertBefore(editor, textarea);

        function syncBody() {
            textarea.value = editor.innerHTML.trim();
        }

        editor.addEventListener("input", syncBody);
        textarea.form.addEventListener("submit", syncBody);
    });
})();
