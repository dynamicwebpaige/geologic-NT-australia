import struct
import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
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
            if shape_type == 5 or shape_type == 3: # Polygon or PolyLine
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

print("Loading data...")
geo_records = parse_dbf('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_INTERP_2500K.dbf')
geo_bbox, geo_shapes = parse_shp('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_INTERP_2500K.shp')
fault_bbox, fault_shapes = parse_shp('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_FAULTS_2500K.shp')

# Identify Carbonates
carbonate_keywords = ['limestone', 'dolomite', 'carbonate', 'calc-silicate', 'marble']
carbonate_indices = []
for i, r in enumerate(geo_records):
    desc = r.get('LITHDESCN1', '').lower()
    if any(k in desc for k in carbonate_keywords):
        carbonate_indices.append(i)

# Colors for LITHCLASS
color_map = {
    'Sedimentary': 'navajowhite',
    'Igneous': 'lightcoral',
    'Metamorphic': 'lightgreen',
    '': 'lightgrey'
}

print("Plotting Regional Geology and Faults...")
fig, ax = plt.subplots(figsize=(12, 12))
for i, shape in enumerate(geo_shapes):
    if shape['type'] == 5:
        lith = geo_records[i].get('LITHCLASS', '')
        color = color_map.get(lith, 'white')
        for poly in shape['geometry']:
            ax.add_patch(patches.Polygon(poly, facecolor=color, edgecolor='grey', linewidth=0.1, alpha=0.8))

for shape in fault_shapes:
    if shape['type'] == 3:
        for line in shape['geometry']:
            x, y = zip(*line)
            ax.plot(x, y, color='black', linewidth=0.5)

ax.set_xlim(geo_bbox[0], geo_bbox[2])
ax.set_ylim(geo_bbox[1], geo_bbox[3])
ax.set_title("Regional Geology and Faults")
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")

# Custom Legend
legend_elements = [patches.Patch(facecolor=color, edgecolor='grey', label=lith if lith else 'Unknown')
                   for lith, color in color_map.items()]
ax.legend(handles=legend_elements, loc='upper right')

plt.savefig('regional_geology.png', dpi=300)
print("Saved regional_geology.png")

print("Plotting Carbonate Rocks...")
fig2, ax2 = plt.subplots(figsize=(12, 12))
# Draw all units in light grey background
for i, shape in enumerate(geo_shapes):
    if shape['type'] == 5:
        for poly in shape['geometry']:
            ax2.add_patch(patches.Polygon(poly, facecolor='lightgrey', edgecolor='none', alpha=0.3))

# Highlight carbonates in blue
for i in carbonate_indices:
    shape = geo_shapes[i]
    if shape['type'] == 5:
        for poly in shape['geometry']:
            ax2.add_patch(patches.Polygon(poly, facecolor='blue', edgecolor='darkblue', linewidth=0.2, alpha=0.9))

ax2.set_xlim(geo_bbox[0], geo_bbox[2])
ax2.set_ylim(geo_bbox[1], geo_bbox[3])
ax2.set_title("Identified Carbonate Rock Locations")
ax2.set_xlabel("Longitude")
ax2.set_ylabel("Latitude")
plt.savefig('carbonate_locations.png', dpi=300)
print("Saved carbonate_locations.png")
