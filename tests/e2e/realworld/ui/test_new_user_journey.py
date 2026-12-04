"""E2E in the browser: a new user's first session.

TODO(you). Page objects live in src/qa/pages/; add the ones this path needs
(RegisterPage, SettingsPage, ArticlePage) following LoginPage and EditorPage.
  1. sign up on /register: the nav shows the new username
  2. publish an article in the editor (EditorPage.publish_article returns the API response)
  3. on the article page, post a comment, then delete it
  4. in /settings, change the bio
  5. log out, log back in on /login: the bio is still the new one (check it through the API
     or the settings page: profile pages are broken, see tests/component/realworld/ui/test_profile.py)

Until a test exists here, Jenkins's "E2E / RealWorld UI" branch reports "No tests selected".
"""
