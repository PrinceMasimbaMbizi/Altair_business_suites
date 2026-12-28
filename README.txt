ALTair Business Suite - separate page templates

Copy app.py to the project root. Copy every HTML file in templates/ into your project's templates/ folder. Keep your existing static/ folder, requirements, environment variables, and database unchanged.

This build changes only the template routing shim: each Flask route now renders its named template instead of routing every screen through index.html. The original route handlers and database logic are retained.

Test in a staging deployment before replacing the live app. This package has Python syntax and Jinja template compilation checks, but live MySQL/API integration cannot be verified outside your Render environment.
