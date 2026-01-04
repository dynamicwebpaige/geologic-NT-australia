import struct

def parse_shp(filename):
    with open(filename, 'rb') as f:
        # File Header (100 bytes)
        header = f.read(100)
        # Bounding Box: Xmin, Ymin, Xmax, Ymax (Double, 8 bytes each)
        # Starting at offset 36
        bbox = struct.unpack('<dddd', header[36:68])
        print(f"BBox: {bbox}")
        
        shapes = []
        while True:
            # Record Header (8 bytes)
            rec_header = f.read(8)
            if not rec_header: break
            rec_num, content_len = struct.unpack('>II', rec_header)
            
            # Record Content
            rec_content = f.read(content_len * 2)
            shape_type = struct.unpack('<I', rec_content[:4])[0]
            
            if shape_type == 5: # Polygon
                # Box (4 doubles), NumParts (1 int), NumPoints (1 int)
                # Parts (NumParts ints), Points (NumPoints pairs of doubles)
                num_parts, num_points = struct.unpack('<II', rec_content[36:44])
                parts = struct.unpack(f'<{num_parts}I', rec_content[44:44 + 4*num_parts])
                points = []
                pt_offset = 44 + 4*num_parts
                for i in range(num_points):
                    pt = struct.unpack('<dd', rec_content[pt_offset + i*16 : pt_offset + (i+1)*16])
                    points.append(pt)
                shapes.append({'type': 'Polygon', 'parts': parts, 'points': points})
            elif shape_type == 3: # PolyLine
                num_parts, num_points = struct.unpack('<II', rec_content[36:44])
                parts = struct.unpack(f'<{num_parts}I', rec_content[44:44 + 4*num_parts])
                points = []
                pt_offset = 44 + 4*num_parts
                for i in range(num_points):
                    pt = struct.unpack('<dd', rec_content[pt_offset + i*16 : pt_offset + (i+1)*16])
                    points.append(pt)
                shapes.append({'type': 'PolyLine', 'parts': parts, 'points': points})
            else:
                shapes.append({'type': shape_type})
        return bbox, shapes

bbox, shapes = parse_shp('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_INTERP_2500K.shp')
print(f"Parsed {len(shapes)} shapes from geology shp.")
bbox_f, shapes_f = parse_shp('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_FAULTS_2500K.shp')
print(f"Parsed {len(shapes_f)} shapes from faults shp.")
