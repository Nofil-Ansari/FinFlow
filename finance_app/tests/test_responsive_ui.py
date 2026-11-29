import os
import unittest
from app import create_app, db
from app.models.user import User


class ResponsiveUITestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        self.user = User(name="Test User", email="responsive@example.com")
        self.user.set_password("password123")
        db.session.add(self.user)
        db.session.commit()

        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.app_context.pop()

    def login(self):
        return self.client.post(
            '/auth/login',
            data={'email': 'responsive@example.com', 'password': 'password123'},
            follow_redirects=True
        )

    def test_base_template_has_viewport_and_mobile_drawer_elements(self):
        """Verify base.html has responsive viewport meta and mobile drawer backdrop & close button."""
        self.login()
        res = self.client.get('/dashboard/')
        self.assertEqual(res.status_code, 200)
        html = res.data.decode('utf-8')

        # Viewport meta tag
        self.assertIn('<meta name="viewport" content="width=device-width, initial-scale=1.0">', html)

        # Mobile drawer backdrop overlay
        self.assertIn('id="sidebarBackdrop"', html)
        self.assertIn('class="sidebar-backdrop"', html)

        # Mobile sidebar controls
        self.assertIn('id="mobileToggle"', html)
        self.assertIn('id="mobileSidebarClose"', html)
        self.assertIn('id="sidebarToggle"', html)

    def test_css_contains_multi_tier_responsive_media_queries(self):
        """Verify style.css contains structured responsive tiers from desktop to small mobile."""
        css_path = os.path.join(self.app.root_path, 'static', 'css', 'style.css')
        self.assertTrue(os.path.exists(css_path), "style.css must exist")

        with open(css_path, 'r', encoding='utf-8') as f:
            css = f.read()

        # Check CSS tokens and aliases
        self.assertIn('--card-bg:', css)

        # Check mobile drawer & backdrop classes
        self.assertIn('.sidebar-backdrop', css)
        self.assertIn('.sidebar-backdrop.active', css)
        self.assertIn('body.sidebar-locked', css)
        self.assertIn('.mobile-sidebar-close', css)

        # Check table touch scrolling & custom scrollbars
        self.assertIn('-webkit-overflow-scrolling: touch;', css)
        self.assertIn('.table-container::-webkit-scrollbar', css)

        # Check multi-tier media query breakpoints
        self.assertIn('@media (min-width: 1440px)', css)
        self.assertIn('@media (max-width: 1280px)', css)
        self.assertIn('@media (max-width: 1024px)', css)
        self.assertIn('@media (max-width: 768px)', css)
        self.assertIn('@media (max-width: 480px)', css)
        self.assertIn('@media (max-width: 360px)', css)

        # iOS auto-zoom guard (16px input font size at <= 768px)
        self.assertIn('font-size: 16px;', css)

    def test_app_js_contains_drawer_and_touch_handlers(self):
        """Verify app.js includes backdrop click, close button, escape key, and resize handlers."""
        js_path = os.path.join(self.app.root_path, 'static', 'js', 'app.js')
        self.assertTrue(os.path.exists(js_path), "app.js must exist")

        with open(js_path, 'r', encoding='utf-8') as f:
            js = f.read()

        self.assertIn('sidebarBackdrop', js)
        self.assertIn('mobileSidebarClose', js)
        self.assertIn('sidebar-locked', js)
        self.assertIn('Escape', js)
        self.assertIn('resize', js)

    def test_ai_advisor_template_has_responsive_rules(self):
        """Verify ai/advisor.html contains responsive media queries for score card and grids."""
        advisor_path = os.path.join(self.app.root_path, 'templates', 'ai', 'advisor.html')
        self.assertTrue(os.path.exists(advisor_path), "advisor.html must exist")

        with open(advisor_path, 'r', encoding='utf-8') as f:
            template = f.read()

        self.assertIn('@media (max-width: 1024px)', template)
        self.assertIn('@media (max-width: 768px)', template)
        self.assertIn('@media (max-width: 480px)', template)
        self.assertIn('.health-score-card', template)
        self.assertIn('.health-metrics', template)

    def test_reports_and_dashboard_use_responsive_classes(self):
        """Verify reports and dashboard render with responsive classes instead of fragile styles."""
        self.login()
        res_reports = self.client.get('/reports/')
        self.assertEqual(res_reports.status_code, 200)
        html_reports = res_reports.data.decode('utf-8')
        self.assertIn('reports-top-bar', html_reports)
        self.assertIn('reports-export-toolbar', html_reports)
        self.assertIn('leakage-banner', html_reports)

        res_dash = self.client.get('/dashboard/')
        self.assertEqual(res_dash.status_code, 200)
        html_dash = res_dash.data.decode('utf-8')
        self.assertIn('kpi-grid', html_dash)
        self.assertIn('chart-card', html_dash)


if __name__ == '__main__':
    unittest.main()
