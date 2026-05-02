(function () {
    function ruleState(password) {
        return {
            length: password.length >= 8,
            uppercase: /[A-Z]/.test(password),
            lowercase: /[a-z]/.test(password),
            number: /[0-9]/.test(password),
            special: /[^A-Za-z0-9]/.test(password),
        };
    }

    function updateRules(input, rules) {
        var state = ruleState(input.value);
        rules.forEach(function (rule) {
            var key = rule.dataset.rule;
            rule.classList.toggle("is-met", Boolean(state[key]));
        });
    }

    document.addEventListener("DOMContentLoaded", function () {
        document.querySelectorAll("[data-password-rules]").forEach(function (input) {
            var panel = input.closest(".password-panel");
            if (!panel) {
                return;
            }

            var rules = Array.prototype.slice.call(panel.querySelectorAll("[data-rule]"));
            updateRules(input, rules);
            input.addEventListener("input", function () {
                updateRules(input, rules);
            });
        });
    });
})();
