# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Expense Tracker - A Django-based personal finance tracking application with premium glassmorphism UI. Users can track expenses, manage categories, set budgets, and view visual analytics.

## Common Development Commands

### Run Development Server
```bash
python manage.py runserver 8000
```

### Database Operations
```bash
# Apply migrations
python manage.py migrate

# Create new migrations
python manage.py makemigrations

# Create superuser
python manage.py createsuperuser
```

### Static Files
```bash
# Collect static files for production
python manage.py collectstatic
```

### Django Shell
```bash
python manage.py shell
```

### Check for Issues
```bash
python manage.py check
```

## Architecture

### Django Project Structure
```
expense_tracker/          # Project configuration
├── settings.py           # Django settings (DEBUG=True, SQLite)
├── urls.py              # Root URL config (includes expenses.urls)
└── wsgi.py

expenses/                 # Main app
├── models.py            # Expense, Category, Budget models
├── views.py             # All views (FBV with @login_required)
├── forms.py             # ModelForms for Expense, Category, Budget
├── urls.py              # App URL patterns
├── admin.py             # Admin registration
├── templatetags/        # Custom template filters (division, sum)
└── migrations/
```

### Key Models
- **Expense**: user, title, amount, category (FK), date, notes
- **Category**: name, icon, color, user (FK optional for global)
- **Budget**: user, category (FK), amount, period (weekly/monthly/yearly), start_date

### Views Pattern
All views are function-based with `@login_required`. Views filter by `request.user` for data isolation. Context passed to templates includes querysets and computed aggregates.

### Templates
- `base.html` - Glassmorphism layout with sidebar, topbar, auth fallback
- `expenses/*.html` - Dashboard, lists, forms for each model
- `registration/login.html`, `register.html` - Glassmorphism auth cards

### Static Assets
- `static/css/style.css` - Design system, components, layout
- `static/css/dashboard.css` - Dashboard-specific styles
- `static/js/main.js` - Sidebar toggle, form helpers, toast utility

### Custom Template Tags
`expenses/templatetags/custom_filters.py`:
- `divide` - division filter for averages
- `sum_budget_amounts` - aggregate budget totals

## Glassmorphism Design System

CSS custom properties in `:root` (style.css):
- `--card`: rgba(255,255,255,0.8) with backdrop-filter: blur(16px)
- `--border`: rgba(100,116,139,0.15) thin borders
- Accent gradients: `--gradient-primary` (lavender), `--gradient-secondary` (sky), `--gradient-success` (mint), `--gradient-warning` (pink)
- Radius: `--border-radius: 16px`

## URLs

| Path | View | Name |
|------|------|------|
| `/` | dashboard | dashboard |
| `/expenses/` | expense_list | expense_list |
| `/expenses/add/` | expense_create | expense_create |
| `/expenses/<pk>/edit/` | expense_edit | expense_edit |
| `/categories/` | category_list | category_list |
| `/categories/add/` | category_create | category_create |
| `/budgets/` | budget_list | budget_list |
| `/budgets/add/` | budget_create | budget_create |
| `/login/`, `/register/`, `/logout/` | auth views | login, register, logout |
| `/api/chart-data/` | api_chart_data | api_chart_data |

## Development Notes

- **Authentication**: Uses Django's built-in auth (UserCreationForm, AuthenticationForm)
- **Data Isolation**: All queries filter by `request.user` 
- **Charts**: Chart.js loaded via CDN in dashboard template
- **Forms**: ModelForms with user-filtered category choices
- **No test suite** - manual testing via browser
- **SQLite** for development, configure DATABASES for production
- **DEBUG=True** in settings - change for production