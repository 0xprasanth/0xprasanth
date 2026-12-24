from html import escape
from textwrap import wrap

from dashboard import palette, short


def illustration(project_id, bg, line, accent):
    if project_id == "repolens":
        return f'''
<path d="M31 45H65C82 45 76 24 94 24H130V66H94C76 66 82 45 65 45
         M130 45H168C186 45 178 24 198 24H222M168 45C186 45 178 66 198 66H222"/>
<path stroke="{accent}" d="M31 45H168C186 45 178 24 198 24H222"/>
<g fill="{bg}">
 <circle cx="95" cy="24" r="5"/><circle cx="95" cy="66" r="5"/>
 <circle cx="222" cy="66" r="5"/>
 <g stroke="{accent}"><circle cx="31" cy="45" r="6"/><circle cx="222" cy="24" r="6"/></g>
</g>
<circle cx="130" cy="45" r="21" fill="{bg}" stroke="{accent}"/>
<path d="M120 40L115 45L120 50M140 40L145 45L140 50M133 36L127 54" stroke="{accent}"/>'''
    if project_id == "jobtrac":
        columns = []
        for x, count in [(39, 3), (103, 2), (167, 1)]:
            columns.append(f'<path d="M{x} 18h22" stroke-width="4"/>')
            for i in range(count):
                y = 28 + 17 * i
                columns.append(f'<rect x="{x}" y="{y}" width="54" height="12" rx="4" fill="{line}" stroke="none"/>'
                               f'<path d="M{x+7} {y+6}h1m6 0h{24-i*5}"/>')
        return "".join(columns) + f'''
<path d="M167 18h22M111 51h1m6 0h19" stroke="{accent}" stroke-width="3"/>
<circle cx="207" cy="59" r="15" fill="{bg}" stroke="{accent}"/>
<path d="M200 59l5 5 9-10" stroke="{accent}" stroke-width="3"/>'''
    if project_id == "projectmind":
        return f'''
<path d="M28 35h34M41 45h21M23 55h39M180 35h40M180 45h56M180 55h24" stroke="{line}" stroke-width="4"/>
<rect x="61" y="27" width="119" height="38" rx="6" fill="{bg}" stroke="{line}"/>
<rect x="74" y="21" width="95" height="50" rx="6" fill="{bg}"/>
<path d="M87 34h36M87 46h51M87 58h26" stroke-width="3"/>
<g stroke="{accent}" stroke-width="4">
 <circle cx="155" cy="42" r="19" fill="{bg}"/>
 <path d="M169 56l15 15"/><path stroke-width="3" d="M146 36h13M146 42h18M146 48h9"/>
</g>'''
    return f'<path d="M102 28L82 45L102 62M158 28L178 45L158 62M139 20L121 70" stroke="{accent}" stroke-width="4"/>'


def render(project, stats, theme):
    bg, end, ink, muted, line, accent = palette(theme)
    name = escape(short(project["name"], 17))
    description = project["description"]
    rows = wrap(description, width=29, max_lines=3, placeholder="…")
    body = "".join(f'<text x="18" y="{139+i*19}">{escape(row)}</text>' for i, row in enumerate(rows))
    stack = escape(short(" · ".join(project["stack"]), 30))
    stack_row = ""
    details = stack
    if stats:
        stack_row = f'<text x="18" y="203" font-size="13" font-weight="600" fill="{accent}">{stack}</text>'
        details = escape(short(" · ".join(stats), 32))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="260" height="264" viewBox="0 0 260 264"
 font-family="system-ui, sans-serif" fill="{ink}" font-weight="500">
<title>{name}</title>
<desc>{escape(description)}</desc>
<defs>
 <linearGradient id="paper" x2="1" y2="1"><stop stop-color="{bg}"/><stop offset="1" stop-color="{end}"/></linearGradient>
 <pattern id="dots" width="12" height="12" patternUnits="userSpaceOnUse">
  <circle cx="4" cy="3" r="1" fill="{line}"/>
 </pattern>
</defs>
<rect x=".5" y=".5" width="259" height="257" rx="16" fill="url(#paper)" stroke="{line}"/>
<rect x="14" y="10" width="232" height="72" fill="url(#dots)"/>
<g fill="none" stroke="{muted}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
{illustration(project["id"], bg, line, accent)}
</g>
<text x="18" y="113" font-weight="750" font-size="22">{name}</text>
<g font-size="14" font-weight="400">{body}</g>
{stack_row}
<path d="M18 218H242" stroke="{line}"/>
<text x="18" y="241" font-size="13" fill="{muted}">{details}</text>
</svg>'''
