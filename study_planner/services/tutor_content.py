# Ready-made explanations and practice questions for Django topics.
# Used when the student asks about Django and AI is not available.

DJANGO = {
    "mvt": {
        "aliases": ("mvt", "model view template", "model-view-template"),
        "explanation": (
            "Django's MVT pattern separates an application into Model, View and Template. "
            "A Model describes and manages data, a View handles a request and decides what response to return, "
            "and a Template presents information as HTML. For example, a view can read a list of books "
            "from a model and pass it to a template that displays the books."
        ),
        "questions": [
            ("What does MVT stand for?", "Model, View and Template."),
            ("What is the role of a Model?", "It describes data and provides a way to work with stored records."),
            ("What does a View do?", "It handles a request and returns a response."),
            ("What is the purpose of a Template?", "It presents data in a rendered page, commonly HTML."),
            ("How could MVT display a list of books?", "A view retrieves books from a model and passes them to a template."),
            ("Where would a book's title field be defined?", "In the Book model."),
            ("Which component chooses the response for a request?", "The view."),
            ("How can a template display several books?", "It can loop over the books passed in its context."),
            ("What is context in a rendered template?", "The values supplied to the template by the view."),
            ("Why separate these components?", "It makes data, request handling and presentation easier to maintain independently."),
        ],
    },
    "models": {
        "aliases": ("django models", "django model", "models and database migrations", "models", "model"),
        "explanation": (
            "A Django model is a Python class that describes stored data. Its fields define values such as "
            "a book's title or publication date. Django's ORM lets you create, retrieve, update and delete "
            "records using Python. Migrations turn model changes into database schema changes."
        ),
        "questions": [
            ("What is a Django model?", "A Python class that describes a data structure stored in a database."),
            ("What does a model field represent?", "A property of a record, such as a book's title."),
            ("What is the purpose of Django's ORM?", "It lets you work with database records using Python objects and queries."),
            ("What are migrations used for?", "They record and apply changes to the database schema."),
            ("How does a ForeignKey relate two models?", "It lets many records of one model reference a record of another model."),
            ("What does a CharField store?", "A string of text with a specified maximum length."),
            ("What does the objects manager provide?", "A way to construct queries for a model's records."),
            ("What does a QuerySet represent?", "A collection of database results that can be filtered or ordered."),
            ("What does filter() return?", "A QuerySet containing records that match the conditions."),
            ("What is the purpose of makemigrations?", "It creates migration files describing model changes."),
        ],
    },
    "templates": {
        "aliases": ("django templates", "templates and template inheritance", "template inheritance", "templates"),
        "explanation": (
            "Django templates define how a page is displayed. A view passes a context of values to a template, "
            "which can display variables and use tags for loops or conditions. Template inheritance lets "
            "pages reuse a shared base layout through blocks."
        ),
        "questions": [
            ("What is a Django template?", "A file that describes how a page is rendered."),
            ("What is template context?", "The values passed to the template for display."),
            ("How can a template display a list?", "Use a for tag to loop over the items."),
            ("What does template inheritance provide?", "A shared layout that child templates can extend."),
            ("What is a template block?", "A named section that a child template can replace."),
            ("How is a variable displayed in a template?", "Use double braces around the variable name."),
            ("What is the purpose of an if tag?", "It conditionally displays part of a template."),
            ("What does an extends tag do?", "It identifies the parent template to inherit from."),
            ("Why use an include tag?", "To reuse a smaller template fragment."),
            ("Where does a view supply template values?", "In the context passed when rendering the template."),
        ],
    },
    "views": {
        "aliases": ("url routing", "django views", "routing and views", "views"),
        "explanation": (
            "Django URL routing matches a request path to a view. The view receives the request, "
            "can work with models or templates, and returns a response. For example, a books path "
            "can call a view that renders a page of books."
        ),
        "questions": [
            ("What does URL routing do?", "It matches a request path to a view."),
            ("What does a view receive?", "A request object and any values captured from the path."),
            ("What does a view return?", "A response to the request."),
            ("How can a view display a page?", "It can render a template with context values."),
            ("Why use a path parameter?", "To pass a value from the URL, such as a book identifier, to a view."),
            ("What does a URL pattern describe?", "A path pattern and the view that handles it."),
            ("What is a function-based view?", "A Python function that accepts a request and returns a response."),
            ("How can a view return an HTML page?", "It can render a template with context."),
            ("Why name a URL pattern?", "So other parts of the application can refer to it by name."),
            ("What is the role of an app URL configuration?", "It groups the URL patterns for that application."),
        ],
    },
    "forms": {
        "aliases": ("django forms", "forms and validation", "forms"),
        "explanation": (
            "Django forms describe input fields and validate submitted data. A view can bind submitted "
            "values to a form, call is_valid(), and use cleaned_data when validation succeeds. "
            "If validation fails, the form can display field errors."
        ),
        "questions": [
            ("What does a Django form define?", "Input fields and their validation rules."),
            ("What does binding a form mean?", "Providing submitted values to the form."),
            ("What does is_valid() do?", "It runs validation and reports whether the submitted data is valid."),
            ("Where are valid, converted values available?", "In cleaned_data after successful validation."),
            ("How can a page show invalid input?", "Render the form with its validation errors."),
            ("What is an unbound form?", "A form without submitted data attached."),
            ("What does a required field mean?", "The user must supply a value for validation to succeed."),
            ("What is a ModelForm?", "A form whose fields can be generated from a model."),
            ("What does a form's errors attribute contain?", "Validation errors associated with the form."),
            ("Why use a date field in a form?", "It validates and converts input into a date value."),
        ],
    },
}

def django_material(query, topic=""):
    # check the question first, then the selected topic name
    for text in (query.lower(), topic.lower()):
        is_django = (
            "django" in text
            or "mvt" in text
            or "model-view-template" in text
        )
        if not is_django:
            continue

        for item in DJANGO.values():
            for alias in item["aliases"]:
                if alias in text:
                    return item

    return None