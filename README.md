# opg-maintenance

The Office of the Public Guardian maintenance service: Managed by opg-org-infra &amp; Terraform

A service that serves maintenance pages for other OPG digital services using the GOV.UK design system.

## Usage

Create templates and routing to deploy a page for your service.

Templates are in `service-maintenance/web/templates`.

Routers are added to `service-maintenance/internal/server/server.go`.

So to create a new maintenance page create a new template `service-maintenance/web/templates/my_service_maintenance.page.gohtml`

```go
{{ template "default" . }}

{{ define "title" }}My Service{{ end }}

{{ define "main" }}
  <h1 class="govuk-heading-xl">Sorry, My Service is unavailable</h1>
  <p class="govuk-body">My Service will be restored shortly</p>
{{ end }}
```

And add a new router for it in `service-maintenance/internal/server/server.go`

```go
router.Handle("/my-service", handlers.StaticMaintenanceHandler("My Service", "my_service_maintenance.page.gohtml"))
```

## Testing your changes

To see your maintenance page locally, run the following command:

```bash
cd service-maintenance
docker compose up --build
```

Then visit `http://localhost:9005/<route>` in your browser, replacing `<route>` with the path you added in `server.go` (see above).

For example, the digideps maintenance page has this route in server.go:

```go
router.Handle("/en-gb/complete-the-deputy-report", handlers.StaticMaintenanceHandler("Complete the deputy report English", "digideps_en_maintenance.page.gohtml"))
```

...so it is accessible at http://localhost:9005/en-gb/complete-the-deputy-report.

## Check deployed routes

Install the checker dependency in a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r scripts/requirements.txt
```

Check all registered routes on the default host (maintenance.opg.service.justice.gov.uk), or supply a hostname prefix:

```bash
python scripts/check_maintenance_routes.py
python scripts/check_maintenance_routes.py 204
python scripts/check_maintenance_routes.py 204 --verbose
python scripts/check_maintenance_routes.py 204 --pause 1.5
```

The checker waits 3 seconds between requests by default. Use `--pause` to change this delay in seconds, or `--pause 0` to disable it.

The checker reports HTTP status codes and HTML5 parsing errors. Use `--verbose` to also print each response's HTML. The script exits with a non-zero status if a request fails, returns a non-success status, or contains malformed HTML.
