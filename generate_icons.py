"""Generate PWA icons for the Order PDF Generator app"""
from PIL import Image, ImageDraw, ImageFont
import os

def create_icon(size, output_path):
    # Create image with gradient-like background
    img = Image.new('RGB', (size, size), '#667eea')
    draw = ImageDraw.Draw(img)
    
    # Draw a simple document icon
    margin = size // 6
    doc_width = size - 2 * margin
    doc_height = size - 2 * margin
    
    # Document background (white rectangle)
    draw.rectangle(
        [margin, margin, size - margin, size - margin],
        fill='white',
        outline='#5568d3',
        width=max(2, size // 50)
    )
    
    # Folded corner effect
    corner_size = size // 5
    draw.polygon([
        (size - margin - corner_size, margin),
        (size - margin, margin + corner_size),
        (size - margin - corner_size, margin + corner_size)
    ], fill='#e0e0e0')
    
    # Lines representing text
    line_margin = margin + size // 8
    line_height = size // 15
    line_gap = size // 10
    
    for i in range(4):
        y = line_margin + size // 5 + i * line_gap
        line_width = doc_width - size // 4 if i < 3 else doc_width // 2
        draw.rectangle(
            [line_margin, y, line_margin + line_width - size // 8, y + line_height],
            fill='#667eea'
        )
    
    # Save
    img.save(output_path, 'PNG')
    print(f"Created: {output_path}")

if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    static_dir = os.path.join(script_dir, 'static')
    
    create_icon(192, os.path.join(static_dir, 'icon-192.png'))
    create_icon(512, os.path.join(static_dir, 'icon-512.png'))
    print("Icons generated successfully!")
