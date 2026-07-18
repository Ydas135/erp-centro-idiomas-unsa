/** @odoo-module **/

document.addEventListener("DOMContentLoaded", () => {
    const anchorLinks = document.querySelectorAll(
        'a[href^="#"]'
    );

    for (const link of anchorLinks) {
        link.addEventListener("click", (event) => {
            const selector = link.getAttribute("href");

            if (!selector || selector === "#") {
                return;
            }

            const target = document.querySelector(selector);

            if (!target) {
                return;
            }

            event.preventDefault();

            target.scrollIntoView({
                behavior: "smooth",
                block: "start",
            });
        });
    }
});