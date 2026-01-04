import struct
import csv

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
            if shape_type == 5 or shape_type == 3:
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

geo_records = parse_dbf('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_INTERP_2500K.dbf')
geo_bbox, geo_shapes = parse_shp('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_INTERP_2500K.shp')
fault_bbox, fault_shapes = parse_shp('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_FAULTS_2500K.shp')

# BBox: (xmin, ymin, xmax, ymax)
xmin, ymin, xmax, ymax = geo_bbox
width = 800
height = (ymax - ymin) / (xmax - xmin) * width

def scale(x, y):
    sx = (x - xmin) / (xmax - xmin) * width
    sy = height - (y - ymin) / (ymax - ymin) * height
    return sx, sy

color_map = {
    'Sedimentary': '#FFDEAD',
    'Igneous': '#F08080',
    'Metamorphic': '#90EE90',
    '': '#D3D3D3'
}

# Regional Geology
with open('regional_geology.svg', 'w') as f:
    f.write(f'<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n')
    f.write(f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">\n')
    f.write('<rect width="100%" height="100%" fill="white" />\n')
    for i, shape in enumerate(geo_shapes):
        if shape['type'] == 5:
            lith = geo_records[i].get('LITHCLASS', '')
            color = color_map.get(lith, '#FFFFFF')
            for poly in shape['geometry']:
                pts_str = " ".join([f"{scale(px, py)[0]},{scale(px, py)[1]}" for px, py in poly])
                f.write(f'<polygon points="{pts_str}" fill="{color}" stroke="grey" stroke-width="0.1" />\n')
    for shape in fault_shapes:
        if shape['type'] == 3:
            for line in shape['geometry']:
                pts_str = " ".join([f"{scale(px, py)[0]},{scale(px, py)[1]}" for px, py in line])
                f.write(f'<polyline points="{pts_str}" fill="none" stroke="black" stroke-width="0.5" />\n')
    f.write('</svg>\n')

# Carbonate Highlight
carbonate_keywords = ['limestone', 'dolomite', 'carbonate', 'calc-silicate', 'marble']
with open('carbonate_locations.svg', 'w') as f:
    f.write(f'<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n')
    f.write(f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">\n')
    f.write('<rect width="100%" height="100%" fill="white" />\n')
    for i, shape in enumerate(geo_shapes):
        if shape['type'] == 5:
            desc = geo_records[i].get('LITHDESCN1', '').lower()
            is_carbonate = any(k in desc for k in carbonate_keywords)
            color = "blue" if is_carbonate else "#E0E0E0"
            alpha = "0.8" if is_carbonate else "0.3"
            for poly in shape['geometry']:
                pts_str = " ".join([f"{scale(px, py)[0]},{scale(px, py)[1]}" for px, py in poly])
                f.write(f'<polygon points="{pts_str}" fill="{color}" fill-opacity="{alpha}" stroke="none" />\n')
    f.write('</svg>\n')

print("Saved SVG files.")
