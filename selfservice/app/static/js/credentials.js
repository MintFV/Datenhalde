(function () {
    function copyText(text, button) {
        if (!navigator.clipboard || !text) {
            return;
        }
        navigator.clipboard.writeText(text).then(function () {
            var icon = button.querySelector('i');
            if (!icon) {
                return;
            }
            var previous = icon.className;
            icon.className = 'bi bi-check-lg';
            setTimeout(function () {
                icon.className = previous;
            }, 1500);
        });
    }

    document.querySelectorAll('[data-copy-value], [data-copy-target]').forEach(function (button) {
        button.addEventListener('click', function () {
            var targetId = button.getAttribute('data-copy-target');
            var text = button.getAttribute('data-copy-value');
            if (targetId) {
                var target = document.getElementById(targetId);
                text = target
                    ? (target.getAttribute('data-value') || target.value || target.textContent)
                    : '';
            }
            copyText(text, button);
        });
    });

    var toggle = document.getElementById('password-toggle');
    var password = document.getElementById('mqtt-password');
    if (!toggle || !password) {
        return;
    }
    toggle.addEventListener('click', function () {
        var visible = password.getAttribute('data-visible') === 'true';
        var value = password.getAttribute('data-value') || '';
        var shown = visible ? '••••••••' : value;
        if ('value' in password) {
            password.value = shown;
        } else {
            password.textContent = shown;
        }
        password.setAttribute('data-visible', visible ? 'false' : 'true');
        password.classList.toggle('text-muted', visible);
        var icon = toggle.querySelector('i');
        if (icon) {
            icon.className = visible ? 'bi bi-eye' : 'bi bi-eye-slash';
        }
    });
})();
