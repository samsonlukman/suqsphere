from django import template

register = template.Library()

@register.filter
def split_paragraphs(value):
    return value.split('\n')

@register.filter
def parse_stickers(value):
    """Convert sticker codes to emojis"""
    if not value:
        return value
    
    sticker_map = {
        ':smile:': '😊',
        ':heart:': '❤️',
        ':thumbsup:': '👍',
        ':fire:': '🔥',
        ':pray:': '🙏',
        ':star:': '⭐',
        ':clap:': '👏',
        ':ok:': '👌',
        ':100:': '💯',
        ':muscle:': '💪',
        ':laugh:': '😂',
        ':love:': '😍',
        ':wow:': '😮',
        ':sad:': '😢',
        ':angry:': '😠',
        ':cool:': '😎',
        ':kiss:': '😘',
        ':party:': '🎉',
        ':celebrate:': '🎊',
        ':trophy:': '🏆',
        ':medal:': '🏅',
        ':rocket:': '🚀',
        ':light:': '💡',
        ':gift:': '🎁',
        ':cake:': '🎂',
        ':balloon:': '🎈',
        ':sun:': '☀️',
        ':moon:': '🌙',
        ':rainbow:': '🌈',
        ':check:': '✅',
        ':cross:': '❌',
        ':warning:': '⚠️'
    }
    
    result = str(value)
    for code, emoji in sticker_map.items():
        result = result.replace(code, emoji)
    
    return result