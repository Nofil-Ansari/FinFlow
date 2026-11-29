/**
 * FinanceFlow — Global Application JavaScript
 * Responsive Navigation, Drawer, Alerts & Confirmation Handlers
 */

document.addEventListener('DOMContentLoaded', () => {
    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const mobileToggle = document.getElementById('mobileToggle');
    const sidebarBackdrop = document.getElementById('sidebarBackdrop');
    const mobileSidebarClose = document.getElementById('mobileSidebarClose');

    // Helper functions for mobile drawer
    const openMobileSidebar = () => {
        if (!sidebar) return;
        sidebar.classList.add('mobile-open');
        if (sidebarBackdrop) sidebarBackdrop.classList.add('active');
        document.body.classList.add('sidebar-locked');
    };

    const closeMobileSidebar = () => {
        if (!sidebar) return;
        sidebar.classList.remove('mobile-open');
        if (sidebarBackdrop) sidebarBackdrop.classList.remove('active');
        document.body.classList.remove('sidebar-locked');
    };

    // Desktop sidebar collapse toggle
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', () => {
            if (window.innerWidth > 768) {
                sidebar.classList.toggle('collapsed');
                localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('collapsed'));
            }
        });

        // Restore collapsed state only on desktop viewports
        if (window.innerWidth > 768 && localStorage.getItem('sidebarCollapsed') === 'true') {
            sidebar.classList.add('collapsed');
        }
    }

    // Mobile sidebar toggle button
    if (mobileToggle) {
        mobileToggle.addEventListener('click', (e) => {
            e.stopPropagation();
            if (sidebar && sidebar.classList.contains('mobile-open')) {
                closeMobileSidebar();
            } else {
                openMobileSidebar();
            }
        });
    }

    // Close on backdrop click
    if (sidebarBackdrop) {
        sidebarBackdrop.addEventListener('click', () => {
            closeMobileSidebar();
        });
    }

    // Close on mobile close button click
    if (mobileSidebarClose) {
        mobileSidebarClose.addEventListener('click', () => {
            closeMobileSidebar();
        });
    }

    // Close drawer when clicking any navigation link on mobile
    if (sidebar) {
        const navLinks = sidebar.querySelectorAll('.sidebar-nav .nav-item');
        navLinks.forEach(link => {
            link.addEventListener('click', () => {
                if (window.innerWidth <= 768) {
                    closeMobileSidebar();
                }
            });
        });
    }

    // Close drawer on Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && sidebar && sidebar.classList.contains('mobile-open')) {
            closeMobileSidebar();
        }
    });

    // Window resize handler: reset mobile states if viewport exceeds tablet breakpoint
    window.addEventListener('resize', () => {
        if (window.innerWidth > 768 && sidebar && sidebar.classList.contains('mobile-open')) {
            closeMobileSidebar();
        }
    });

    // Auto-dismiss flash messages after 5 seconds
    document.querySelectorAll('.flash').forEach(flash => {
        setTimeout(() => {
            flash.style.opacity = '0';
            flash.style.transform = 'translateY(-10px)';
            setTimeout(() => flash.remove(), 300);
        }, 5000);
    });

    // Confirm delete actions
    document.querySelectorAll('form[data-confirm]').forEach(form => {
        form.addEventListener('submit', (e) => {
            if (!confirm(form.dataset.confirm || 'Are you sure?')) {
                e.preventDefault();
            }
        });
    });

    // ---------- Theme Switching & Persistence ----------
    const initThemeToggle = () => {
        const toggleBtns = document.querySelectorAll('#themeToggleBtn, #authThemeToggleBtn');
        if (!toggleBtns.length) return;

        const getCurrentTheme = () => document.documentElement.getAttribute('data-theme') || 'dark';

        const applyTheme = (theme) => {
            document.documentElement.setAttribute('data-theme', theme);
            if (theme === 'light') {
                document.documentElement.classList.add('light-theme');
            } else {
                document.documentElement.classList.remove('light-theme');
            }

            try {
                localStorage.setItem('finflow_theme', theme);
                document.cookie = `finflow_theme=${theme}; path=/; max-age=31536000; SameSite=Lax`;
            } catch (e) {
                console.warn('Theme storage unavailable:', e);
            }

            toggleBtns.forEach(btn => {
                const label = theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';
                btn.setAttribute('aria-label', label);
                btn.setAttribute('title', label);
            });

            // Dispatch global event for Chart.js and UI widgets
            window.dispatchEvent(new CustomEvent('themechange', { detail: { theme } }));
        };

        // Initialize button labels
        const initialTheme = getCurrentTheme();
        toggleBtns.forEach(btn => {
            const label = initialTheme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';
            btn.setAttribute('aria-label', label);
            btn.setAttribute('title', label);

            btn.addEventListener('click', (e) => {
                e.preventDefault();
                const nextTheme = getCurrentTheme() === 'dark' ? 'light' : 'dark';
                applyTheme(nextTheme);
            });
        });

        // Listen for system theme changes if user hasn't explicitly set a preference
        try {
            const mediaQuery = window.matchMedia('(prefers-color-scheme: light)');
            mediaQuery.addEventListener('change', (e) => {
                if (!localStorage.getItem('finflow_theme')) {
                    applyTheme(e.matches ? 'light' : 'dark');
                }
            });
        } catch (e) {}
    };

    initThemeToggle();
});
