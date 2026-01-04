import struct

def parse_dbf(filename):
    with open(filename, 'rb') as f:
        header = f.read(32)
        num_records = struct.unpack('<I', header[4:8])[0]
        header_len = struct.unpack('<H', header[8:10])[0]
        record_len = struct.unpack('<H', header[10:12])[0]
        num_fields = (header_len - 33) // 32
        fields = []
        for _ in range(num_fields):
            field_desc = f.read(32)
            name = field_desc[:11].split(b'\x00')[0].decode('ascii', errors='replace')
            ftype = chr(field_desc[11])
            flen = field_desc[16]
            fields.append((name, ftype, flen))
        f.seek(header_len)
        records = []
        for _ in range(num_records):
            data = f.read(record_len)
            if not data: break
            rec = {}
            off = 1
            for name, ftype, flen in fields:
                val = data[off:off+flen].strip(b' \x00').decode('ascii', errors='replace')
                rec[name] = val
                off += flen
            records.append(rec)
        return records

def parse_shp(filename):
    with open(filename, 'rb') as f:
        header = f.read(100)
        bbox = struct.unpack('<dddd', header[36:68])
        shapes = []
        while True:
            rec_header = f.read(8)
            if not rec_header: break
            _, content_len = struct.unpack('>II', rec_header)
            rec_content = f.read(content_len * 2)
            shape_type = struct.unpack('<I', rec_content[:4])[0]
            if shape_type == 5:
                num_parts, num_points = struct.unpack('<II', rec_content[36:44])
                parts = list(struct.unpack(f'<{num_parts}I', rec_content[44:44 + 4*num_parts]))
                parts.append(num_points)
                pts = []
                pt_offset = 44 + 4*num_parts
                for i in range(num_points):
                    pts.append(struct.unpack('<dd', rec_content[pt_offset + i*16 : pt_offset + (i+1)*16]))
                geometry = []
                for i in range(num_parts):
                    geometry.append(pts[parts[i]:parts[i+1]])
                shapes.append({'type': shape_type, 'geometry': geometry})
            else:
                shapes.append({'type': shape_type})
        return bbox, shapes

def is_point_in_poly(x, y, poly):
    n = len(poly)
    inside = False
    p1x, p1y = poly[0]
    for i in range(n + 1):
        p2x, p2y = poly[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xints = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xints:
                        inside = not inside
        p1x, p1y = p2x, p2y
    return inside

geo_records = parse_dbf('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_INTERP_2500K.dbf')
geo_bbox, geo_shapes = parse_shp('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_INTERP_2500K.shp')

# Define transect: E-W line across the center of the bounding box
xmin, ymin, xmax, ymax = geo_bbox
y_mid = (ymin + ymax) / 2
num_samples = 200
transect_x = [xmin + i * (xmax - xmin) / (num_samples - 1) for i in range(num_samples)]

profile = []
for x in transect_x:
    found = False
    for i, shape in enumerate(geo_shapes):
        if shape['type'] == 5:
            for poly in shape['geometry']:
                if is_point_in_poly(x, y_mid, poly):
                    profile.append(geo_records[i])
                    found = True
                    break
        if found: break
    if not found:
        profile.append({'LITHCLASS': 'Unknown', 'STRAT_UNIT': 'None'})

# Create Cross-Section SVG
color_map = {
    'Sedimentary': '#FFDEAD',
    'Igneous': '#F08080',
    'Metamorphic': '#90EE90',
    'Unknown': '#D3D3D3'
}

width = 800
height = 200
bar_width = width / num_samples

with open('cross_section.svg', 'w') as f:
    f.write(f'<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n')
    f.write(f'<svg width="{width}" height="{height + 50}" xmlns="http://www.w3.org/2000/svg">\n')
    f.write('<rect width="100%" height="100%" fill="white" />\n')
    
    # Draw simple "subsurface" blocks (rectangles colored by lithology)
    for i, unit in enumerate(profile):
        lith = unit.get('LITHCLASS', 'Unknown')
        color = color_map.get(lith, '#FFFFFF')
        # Simulate some vertical structure - top is surface
        f.write(f'<rect x="{i*bar_width}" y="20" width="{bar_width}" height="{height-40}" fill="{color}" />\n')
    
    # Add title and labels
    f.write(f'<text x="10" y="15" font-family="Arial" font-size="12">East-West Geologic Cross-Section (Latitude: {y_mid:.2f})</text>\n')
    f.write(f'<text x="10" y="{height}" font-family="Arial" font-size="10">West ({xmin:.2f})</text>\n')
    f.write(f'<text x="{width-60}" y="{height}" font-family="Arial" font-size="10">East ({xmax:.2f})</text>\n')
    
    # Legend
    lx = 10
    ly = height + 10
    for lith, color in color_map.items():
        f.write(f'<rect x="{lx}" y="{ly}" width="10" height="10" fill="{color}" stroke="black" stroke-width="0.5" />\n')
        f.write(f'<text x="{lx + 15}" y="{ly + 9}" font-family="Arial" font-size="10">{lith}</text>\n')
        lx += 100
    
    f.write('</svg>\n')

print("Saved cross_section.svg")
