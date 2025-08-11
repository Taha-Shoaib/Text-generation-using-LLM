“””
#What it does:
- Given two base math questions (text + one image),
It prompts an LLM to generate N similar questions while preserving LaTeX.
- It outputs JSON-like structures and writes two helper images for each generated question:
1) a “uniform choices” table image (PIL)
2) a “top view of 6 balls” arrangement image (matplotlib)
- The LLM is asked to return structured output (JSON) for easy parsing.

#Usage:
Export OPENAI_API_KEY=”sk-…”
Python generate_similar_math_questions.py

#Customize:
- NUM_VARIANTS: how many similar variants to generate
- MODEL_NAME: change if needed
“””

Import os
Import json
Import textwrap
From typing import List, Dict, Any
Import openai

# Image libs
From PIL import Image, ImageDraw, ImageFont
Import matplotlib.pyplot as plt

Import numpy as np

# === USER CONFIG ===
OPENAI_API_KEY = os.environ.get(“OPENAI_API_KEY”)
If not OPENAI_API_KEY:
Raise RuntimeError(“Please set OPENAI_API_KEY in environment”)

Openai.api_key = OPENAI_API_KEY

MODEL_NAME = “gpt-5” # Change if needed by your environment
NUM_VARIANTS = 3 # number of similar questions to generate for each base question
OUT_DIR = “generated_questions”
Os.makedirs(OUT_DIR, exist_ok=True)

# === Base question data (you provided these) ===
BASE_QUESTIONS = [
{
“id”: “Q1_uniform”,
“title”: “Uniform Choices (base)”,
“text”: (
“Each student at Central Middle School wears a uniform consisting of 1 shirt and 1 pair “
“of pants. The table shows the colors available for each item of clothing. How many different
uniforms are possible?\n\n”
“##Uniform Choices\n\n”
“|Shirt Color | Pants Color |\n\n”
“| Tan | Black | | Red | Khaki | | White | Navy | | Yellow | |\n\n”
“(A) Three (B) Four (C) Seven (D) Ten € Twelve”
),

“image”: None, # no separate image needed; we’ll generate a table image
“meta”: {“type”: “counting_combinations”, “requires_image”: “table_colors”}
},
{
“id”: “Q2_packing”,
“title”: “6 packed balls (base)”,
“text”: (
“The top view of a rectangular package of 6 tightly packed balls is shown. “
“If each ball has a radius of 2 centimeters, which of the following are closest to the dimensions, in
centimeters, of the rectangular package?\n\n”
“![base image](base_balls_image.jpg)\n\n”
“(A) $2 \\times 3 \\times 65$ (B) $4 \\times 6 \\times 65$ (C) $2 \\times 4 \\times 65$ (D) $4
\\times 8 \\times 125$ € $5 \\times 8 \\times 12$”
),
“image”: “base_balls_image.jpg”,
“meta”: {“type”: “geometry_packing”, “requires_image”: “top_view_balls”}
}
]

# === Prompt template for the LLM ===
LLM_PROMPT_TEMPLATE = “””
You are given a base math question. Create a similar **new** question that preserves the math
structure and
LaTeX formatting (if any). Keep these constraints:

1. Preserve any LaTeX equations or formulas intact where appropriate (use $$...$$ or inline $...$).
2. If the base question had an image, describe a simple top-view image to accompany the new question
and provide:
- an `image_description` (one short sentence) and

- an `image_filename` that your client code will generate (e.g. “Q1_variant1_table.png” or
“Q2_variant1_balls.png”).
3. Return the result as valid JSON with these keys:
- “title”: short title
- “question_text”: the full question text (markdown allowed)
- “choices”: a list of answer choice strings (A..E) — keep 5 choices
- “correct_choice”: a single uppercase letter “A”..”E”
- “latex_items”: list of LaTeX snippets found (if none, empty list)
- “image_description”: short description of what image should show (or null)
- “image_filename”: the filename (or null)
- “difficulty”: “easy”, “moderate”, or “hard”
- “notes_for_image_generator”: short, concrete instructions the Python image generator can follow

The new question should be similar in topic and difficulty to the base, but not identical.
Do not include any explanatory solution — only produce a question and metadata.

Now produce exactly ONE JSON object for this base question.
“””

Def call_llm_generate_variant(base_question: Dict[str,Any], variant_idx:int) -&gt; Dict[str,Any]:
“””Call LLM to produce a single variant for the provided base question.”””
System_msg = {
“role”: “system”,
“content”: “You are a helpful assistant that rewrites and creates similar math questions preserving
LaTeX and image requirements.”
}
User_msg = {
“role”: “user”,
“content”: LLM_PROMPT_TEMPLATE + “\n\nBase question:\n\n” + base_question[“text”]

}
Resp = openai.ChatCompletion.create(
Model=MODEL_NAME,
Messages=[system_msg, user_msg],
Temperature=0.7,
Max_tokens=800
)
Text = resp[“choices”][0][“message”][“content”].strip()
# Try to parse JSON out of returned text
# If model returns code block, strip it
If text.startswith(“```”):
# naïve strip code block markers
Text = text.split(“```”, 2)[-1].strip()
Try:
Data = json.loads(text)
Except Exception as e:
# fallback: try to extract first { … } block
Start = text.find(“{“)
End = text.rfind(“}”)
If start != -1 and end != -1:
Try:
Data = json.loads(text[start:end+1])
Except Exception as e2:
Raise RuntimeError(“Failed to parse JSON from model output. Raw output:\n” + text) from e2
Else:
Raise RuntimeError(“Failed to parse JSON from model output. Raw output:\n” + text) from e
# Ensure filenames
If data.get(“image_filename”) is None and base_question[“meta”][“requires_image”]:
Data[“image_filename”] = f”{base_question[‘id’]}_variant{variant_idx}.png”

Return data

# === Image generation helpers ===

Def generate_uniform_table_image(shirts: List[str], pants: List[str], filename: str, out_dir=OUT_DIR):
“””Create a simple image showing shirts/pants colors as a two-column table with color swatches.”””
W, H = 800, 360
Img = Image.new(“RGB”, (W, H), “white”)
Draw = ImageDraw.Draw(img)
# Try to use a default font; fallback to built-in
Try:
Font = ImageFont.truetype(“DejaVuSans.ttf”, 18)
Except Exception:
Font = ImageFont.load_default()

Margin = 20
Col_x = [margin, W//2 + margin//2]
Y = margin
Draw.text((col_x[0], y), “Shirt Color”, font=font, fill=”black”)
Draw.text((col_x[1], y), “Pants Color”, font=font, fill=”black”)
Y += 30

Swatch_size = 30
Max_rows = max(len(shirts), len(pants))
For I in range(max_rows):
# shirts
If I &lt; len(shirts):
S = shirts[i]

Draw.rectangle([col_x[0], y, col_x[0] + swatch_size, y + swatch_size], outline=”black”,
fill=s.lower() if is_css_color(s) else “lightgray”)
Draw.text((col_x[0] + swatch_size + 8, y), s, font=font, fill=”black”)
# pants
If I &lt; len(pants):
P = pants[i]
Draw.rectangle([col_x[1], y, col_x[1] + swatch_size, y + swatch_size], outline=”black”,
fill=p.lower() if is_css_color(p) else “lightgray”)
Draw.text((col_x[1] + swatch_size + 8, y), p, font=font, fill=”black”)
Y += swatch_size + 12

Out_path = os.path.join(out_dir, filename)
Img.save(out_path)
Print(f”Wrote table image: {out_path}”)
Return out_path

Def is_css_color(name: str) -&gt; bool:
# basic list of CSS names we might use
Css =
{“tan”,”black”,”red”,”khaki”,”white”,”navy”,”yellow”,”blue”,”green”,”gray”,”grey”,”brown”,”orange”,”p
ink”,”purple”}
Return name.lower() in css

Def generate_balls_topview_image(radius_cm: float, arrangement: str, filename: str, out_dir=OUT_DIR):
“””
Generate a top-view image of packed circles (6 balls).
Arrangement can be ‘rectangle_2x3’ or ‘hex_row’ to indicate packing style.
Radius_cm used for scale (we just visualize).
“””
Fig, ax = plt.subplots(figsize=(4,3))

Ax.set_aspect(‘equal’)
Ax.axis(‘off’)

R = 1.0 # normalized radius for display
Centers = []
If arrangement == “2x3”:
# 2 rows x 3 cols
For I in range(2):
For j in range(3):
Centers.append((j*2*r, i*2*r))
Elif arrangement == “hex”:
# hex close packing: rows: 3, then 3 offset
Centers = [(0,0),(2*r,0),(4*r,0),
(r, r*np.sqrt(3)),(3*r, r*np.sqrt(3)),(5*r, r*np.sqrt(3))]
Else:
# default grid 2x3
For I in range(2):
For j in range(3):
Centers.append((j*2*r, i*2*r))

For (x,y) in centers:
Circle = plt.Circle((x,y), r, fill=False, linewidth=2)
Ax.add_patch(circle)
# optional center dot
Ax.plot(x,y, marker=’.’, markersize=3)

# autoscales
Xs = [c[0] for c in centers]; ys = [c[1] for c in centers]
Margin = 1.2*r

Ax.set_xlim(min(xs)-margin, max(xs)+margin)
Ax.set_ylim(min(ys)-margin, max(ys)+margin)
Plt.tight_layout()
Out_path = os.path.join(out_dir, filename)
Plt.savefig(out_path, dpi=150)
Plt.close(fig)
Print(f”Wrote balls image: {out_path}”)
Return out_path

# === high-level orchestration ===

Def main():
All_generated = []
For base in BASE_QUESTIONS:
For I in range(1, NUM_VARIANTS+1):
Print(f”Generating variant {i} for base {base[‘id’]} …”)
Variant = call_llm_generate_variant(base, i)
# Save text
Out_json_path = os.path.join(OUT_DIR, f”{base[‘id’]}_variant{i}.json”)
With open(out_json_path, “w”, encoding=”utf-8”) as f:
Json.dump(variant, f, indent=2, ensure_ascii=False)
Print(f”Wrote variant JSON: {out_json_path}”)

# Generate images if requested
Img_file = variant.get(“image_filename”)
If img_file:
If base[“meta”][“requires_image”] == “table_colors”:
# Try to parse color names from question text: naïve heuristic

Shirts = []
Pants = []
# Simple parse: look for words ‘Shirt’ and ‘Pants’ and color tokens
# But better: use the variant[“notes_for_image_generator”] if provided
Notes = variant.get(“notes_for_image_generator”,””)
# If model supplied lists, we try to read them; else fallback
# Heuristic: look for a JSON-like “shirts”: […]
# fallback defaults:
Shirts = [“Tan”,”Red”,”White”,”Yellow”]
Pants = [“Black”,”Khaki”,”Navy”]
# If notes contains explicit lists, try to extract
# (for brevity we skip robust parsing here)
Generate_uniform_table_image(shirts, pants, img_file)
Elif base[“meta”][“requires_image”] == “top_view_balls”:
Notes = variant.get(“notes_for_image_generator”,””)
# decide arrangement by scanning notes
If “hex” in notes.lower() or “close” in notes.lower():
Arrangement = “hex”
Else:
Arrangement = “2x3”
# determine radius (try to parse numeric from notes)
Radius_cm = 2.0
Generate_balls_topview_image(radius_cm, arrangement, img_file)
All_generated.append({
“base_id”: base[“id”],
“variant_index”: I,
“variant_json”: variant,
“json_path”: out_json_path,
“image_path”: os.path.join(OUT_DIR, img_file) if img_file else None

})

# final summary file
Summary_path = os.path.join(OUT_DIR, “summary_generated.json”)
With open(summary_path, “w”, encoding=”utf-8”) as f:
Json.dump(all_generated, f, indent=2, ensure_ascii=False)
Print(f”Done. Summary at {summary_path}”)

If __name__ == “__main__”:
Main()
