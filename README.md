# Stock the Galley ⚓

A Flask-based inventory management dashboard designed for a ship's
galley. **Stock the Galley** helps track ingredient levels, identify
items that are running low, estimate how long supplies will last, and
organize reordering and stock deliveries.

The project combines a web dashboard with inventory-management workflows
and a nautical-themed interface.

## Features

-   **Inventory dashboard** --- View inventory status at a glance,
    including counts of critical, low-stock, and adequately stocked
    items.
-   **Days-left estimates** --- See an estimate of how many days each
    ingredient will last based on its current stock and daily usage.
-   **Reorder recommendations** --- Review suggested order quantities
    and estimated costs for items that need replenishment.
-   **Log stock deliveries** --- Record incoming deliveries and update
    inventory levels.
-   **Add ingredients** --- Add new inventory items to the system.
-   **Edit inventory** --- Update ingredient information and stock
    details.
-   **Ship's log** --- Review logged inventory activity.
-   **Weather information** --- Display a weather update on the
    dashboard when the weather integration is configured.

## Screenshots

Add screenshots of the application to your repository and update the
paths below if you want them to appear in this section.

``` text
screenshots/
└── dashboard.png
```

![Stock the Galley dashboard](screenshots/dashboard.png)

## Tech Stack

-   **Python** --- Application logic
-   **Flask** --- Web application framework
-   **HTML** --- Page templates
-   **CSS** --- Styling and layout
-   **JavaScript** --- Client-side functionality
-   **SQLite** --- Local database
-   **Environment variables** --- Configuration for integrations and
    sensitive settings

## Project Structure

``` text
STOCK-THE-GALLEY/
├── static/
│   ├── script.js
│   └── style.css
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── error.html
│   ├── history.html
│   ├── ingredient_form.html
│   ├── log_stock.html
│   └── reorder.html
├── app.py
├── database.py
├── galley.db
├── integrations.py
├── logic.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

### What the main files do

  -----------------------------------------------------------------------
  File or folder                      Purpose
  ----------------------------------- -----------------------------------
  `app.py`                            Flask application and web routes

  `database.py`                       Database setup and data access

  `logic.py`                          Inventory calculations, stock
                                      analysis, reorder suggestions, and
                                      validation

  `integrations.py`                   External service integrations

  `galley.db`                         SQLite database file

  `templates/`                        HTML templates used by the
                                      application

  `static/`                           CSS and JavaScript assets

  `.env.example`                      Example environment configuration

  `requirements.txt`                  Python package dependencies
  -----------------------------------------------------------------------

## Getting Started

Follow these steps to run the project locally.

### 1. Clone the repository

``` bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
cd YOUR-REPOSITORY
```

Replace the repository URL and folder name with your GitHub repository
details.

### 2. Create a virtual environment

``` bash
python -m venv venv
```

Activate it:

**Windows (PowerShell):**

``` powershell
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**

``` cmd
venv\Scripts\activate
```

**macOS / Linux:**

``` bash
source venv/bin/activate
```

### 3. Install dependencies

``` bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file from the example:

**Windows (PowerShell):**

``` powershell
Copy-Item .env.example .env
```

**Windows (Command Prompt):**

``` cmd
copy .env.example .env
```

**macOS / Linux:**

``` bash
cp .env.example .env
```

Open `.env` and fill in any required values. The exact variable names
and which integrations require credentials are documented in
`.env.example` and the application code.

**Important:** Do not commit your `.env` file, API keys, passwords, or
other secrets to GitHub. Keep `.env` in `.gitignore`. Only commit
`.env.example` with placeholder values.

### 5. Run the application

``` bash
python app.py
```

Open the local address shown in your terminal (typically
`http://127.0.0.1:5000`) in your browser.

To stop the development server, press `Ctrl+C` in the terminal.

## Using the Application

1.  Open the dashboard to review overall inventory status.
2.  Check each ingredient's stock quantity, daily usage, and estimated
    days remaining.
3.  Review low-stock items and their suggested reorder quantities and
    estimated costs.
4.  Use **Add Ingredient** to enter a new ingredient.
5.  Use **Log Stock** to record a delivery and update inventory.
6.  Use **Reorder** to review items that have a suggested order
    quantity.
7.  Visit **Ship's Log** to review recorded stock activity.

The exact fields and available actions are determined by the forms and
routes included in the application.

## Inventory Status

The dashboard groups ingredients by their inventory status:

-   **Critical** --- Items that require immediate attention.
-   **Running Low** --- Items approaching the point where they need to
    be reordered.
-   **OK** --- Items with an adequate amount of stock.

The dashboard also uses inventory and usage information to estimate days
remaining and calculate suggested reorder quantities. These values are
planning estimates and depend on the inventory data entered into the
application.

## Database

The application uses SQLite for local data storage. The project includes
`galley.db`; depending on the database initialization logic, the
application may create or update database tables when it starts.

If you are setting up a fresh copy of the project, check `database.py`
for the database initialization process and whether the existing
`galley.db` should be included or generated locally.

## Configuration and Integrations

External integrations are managed through `integrations.py`. If an
integration requires an API key or other credential, add it to your
local `.env` file using the variable name expected by the project.

The dashboard screenshot includes a weather summary. Weather information
may require a configured external weather service and a working internet
connection. If credentials are missing or the service is unavailable,
integration-dependent information may not display.

## Troubleshooting

**The application will not start** - Confirm that your virtual
environment is activated. - Install the packages with
`pip install -r requirements.txt`. - Check the terminal output for
missing modules or configuration errors.

**The browser cannot connect** - Confirm that `python app.py` is still
running. - Open the local URL printed in the terminal. - Check whether
another application is already using the configured port.

**An integration is not working** - Confirm that the required values are
present in `.env`. - Check that the variable names match those expected
in `integrations.py`. - Confirm that the external service is available
and that your API credentials are valid.

**Inventory information does not look right** - Review the ingredient's
recorded stock quantity and daily usage. - Check the inventory
calculations and validation rules in `logic.py`. - Confirm that the
database contains the expected records.

## Security Notes

-   Never upload `.env` or real API credentials to a public repository.
-   Use `.env.example` to show the required configuration keys without
    exposing their values.
-   Do not publish private or sensitive inventory data.
-   This project is intended to run locally unless it has been
    separately configured and secured for deployment.

## Future Improvements

Possible next steps for the project include:

-   User authentication and role-based access
-   Exportable inventory and reorder reports
-   Supplier and delivery tracking
-   Low-stock notifications
-   More detailed inventory history and usage trends
-   Automated tests for inventory calculations and application routes

## Author

Created as a Python and Flask inventory-management project.

------------------------------------------------------------------------

*Stock the Galley --- keeping the galley stocked and the ship sailing.*
