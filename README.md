# Craft Cove

A Django e-commerce application for managing products, customers, orders and payments through a structured online storefront.

## Overview

Craft Cove demonstrates the implementation of a commerce workflow using Django, including catalogue management, customer accounts, order processing and payment-related functionality.

## Features

- Product catalogue and product management
- Customer registration and authentication
- Shopping and order management
- Payment workflow integration
- Server-rendered storefront
- Static asset and theme management
- Django admin support
- Modular application structure

## Technology Stack

- Python
- Django
- SQLite for local development
- HTML/CSS/JavaScript
- Bootstrap-based UI components

## Project Structure

```text
Craft-Cove/
├── User/          # User/account functionality
├── products/      # Product catalogue
├── orders/        # Order workflows
├── payments/      # Payment functionality
├── templates/     # Django templates
├── static/        # CSS, JavaScript and static assets
├── images/        # Project media/assets
├── config/        # Django project configuration
└── manage.py
```

## Installation

```bash
git clone https://github.com/Eunice-ctrlz/Craft-Cove.git
cd Craft-Cove
python -m venv .venv
```

Activate the environment and install the project's dependencies. If a dependency file is added later, install it with:

```bash
pip install -r requirements.txt
```

Run migrations:

```bash
python manage.py migrate
```

Start the development server:

```bash
python manage.py runserver
```

## Environment Configuration

Use environment variables for secrets and external service credentials. Never commit production credentials or a production Django `SECRET_KEY`.

## Development Database

The repository currently includes a SQLite database for development/demo purposes. A production deployment should use a dedicated database service and environment-based configuration.

## Future Improvements

- Automated test coverage
- REST API layer
- PostgreSQL production configuration
- Containerised deployment
- CI/CD pipeline
- Improved payment webhook handling
- Product search and filtering

## Author

**Eunice Muturi**

GitHub: https://github.com/Eunice-ctrlz
