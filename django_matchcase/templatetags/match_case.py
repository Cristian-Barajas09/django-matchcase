"""match case templatetags"""
from typing import Callable, Optional
from django import template
from django.template.base import Parser, Token, FilterExpression
from django.template.defaulttags import TemplateLiteral
from django.template.smartif import  OPERATORS, EndToken, Literal


register = template.Library()


MATCH_OPERATORS: dict[str, Callable[[template.Context, FilterExpression, FilterExpression]]] = {
    **OPERATORS
}

class MatchParser:
    """match parser"""
    error_class = ValueError

    def __init__(self, tokens: list[str]):
        num_tokens = len(tokens)
        mapped_tokens = []
        index = 0

        while index < num_tokens:
            token = tokens[index]

            if token == "is" and index + 1 < num_tokens and tokens[index + 1] == "not":
                token = "is not"
                index += 1
            elif token == "not" and index + 1 < num_tokens and tokens[index + 1] == "in":
                token = "not in"
                index += 1


            mapped_tokens.append(self.translate_token(token))
            index += 1
        self.tokens = mapped_tokens
        self.position = 0
        self.current_token = self.next_token()

    def translate_token(self, token: str):
        """translate the token"""

        try:
            operator = MATCH_OPERATORS[token]
        except (KeyError, TypeError):
            return self.create_var(token)

        return operator()

    def next_token(self):
        """get the next token"""

        if self.position >= len(self.tokens):
            return EndToken

        retval = self.tokens[self.position]
        self.position += 1
        return retval

    def parse(self):
        """parse the match expression"""
        retval = self.expression()

        if self.current_token is not EndToken:
            raise self.error_class(
                f"Unused '{self.current_token.display()}' at end of if expression."
            )

        return retval


    def expression(self, right_binding_power=0):
        """the the token value"""
        token = self.current_token
        self.current_token = self.next_token()
        left = token.nud(self)

        while right_binding_power < self.current_token.lbp:
            token = self.current_token
            self.current_token = self.next_token()
            left = token.led(left, self)

        return left

    def create_var(self, value):
        """create a new variable for template"""
        return Literal(value)


class TemplateMatchParser(MatchParser):
    """template match parser"""
    error_class = template.TemplateSyntaxError

    def __init__(self, parser: Parser, *args, **kwargs):
        self.template_parser = parser
        super().__init__(*args, *kwargs)

    def create_var(self, value):
        return TemplateLiteral(self.template_parser.compile_filter(value), value)

class MatchNode(template.Node):
    """match node"""

    def __init__(
        self,
        match_value: TemplateLiteral,
        match_conditions: list[tuple[Optional[TemplateLiteral], template.NodeList]]
    ):
        self.match_value = match_value
        self.match_conditions = match_conditions

    def render(self, context):
        for condition, content in self.match_conditions:
            if condition is not None:  # case content
                try:
                    case_condition = condition.eval(context)
                    match_condition = self.match_value.eval(context)
                    match = match_condition == case_condition
                except template.VariableDoesNotExist:
                    match = None
            else:  # default content
                match = True

            if match:
                return content.render(context)

        return ""

@register.tag(name="match")
def match_block(parser: Parser , token: Token):
    """
        The match case tag implementation for django template language
    ::

        {% match user.rol %}
        {% case "admin" %}
            Welcom admin!!!
        {% case "superadmin" %}
            Hi, Spiderman
        {% default %}
            Hi, {{ user.username }}
        {% endmatch %}
    """

    # {% match ... %}
    match_value = token.split_contents()[1:]
    condition = TemplateMatchParser(parser, match_value).parse()
    content = parser.parse(("case", 'default', "endmatch"))
    case_contentlist = []
    next_token = parser.next_token()


    # {% case ... %}
    while next_token.contents.startswith('case'):
        condition_value = next_token.split_contents()[1:]
        case_condition = TemplateMatchParser(parser, condition_value).parse()
        content = parser.parse(("case", 'default', "endmatch"))
        case_contentlist.append((case_condition, content))
        next_token = parser.next_token()

    # {% default %}
    if next_token.contents == "default":
        content = parser.parse(("endmatch",))
        case_contentlist.append((None, content))
        next_token = parser.next_token()

    # {% endmatch %}
    if next_token.contents != "endmatch":
        raise template.TemplateSyntaxError(
            f'Malformed template tag at line {next_token.lineno}: "{next_token.contents}"'
        )


    return MatchNode(condition, case_contentlist)
