from jinja2 import Template


def refresh(target,context):
    if target is None:
        return None
    return Template(str(target)).render(context)
