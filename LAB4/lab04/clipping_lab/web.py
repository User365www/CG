from pathlib import Path
from flask import Flask,render_template,request,jsonify
from .algorithms import clip_segments
from .parsing import parse_input_text

ROOT=Path(__file__).resolve().parent.parent
app=Flask(__name__,template_folder=str(ROOT/"templates"),static_folder=str(ROOT/"static"))

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/clip")
def clip():
    try:
        data=request.get_json(force=True)
        segments=data.get("segments",[])
        mode=data.get("mode","rectangle")
        if mode=="rectangle":
            window=[float(v) for v in data["window"]]
            clipped=clip_segments(segments,mode,window=window)
            shape={"type":"rectangle","window":window}
        elif mode=="polygon":
            polygon=[[float(p[0]),float(p[1])] for p in data["polygon"]]
            clipped=clip_segments(segments,mode,polygon=polygon)
            shape={"type":"polygon","polygon":polygon}
        else: raise ValueError("Неизвестный режим.")
        return jsonify(results=clipped,shape=shape,total=len(segments),
                       visible=sum(v is not None for v in clipped))
    except (KeyError,TypeError,ValueError,IndexError) as e:
        return jsonify(error=str(e)),400

@app.post("/parse")
def parse_file():
    try:
        segments,window=parse_input_text(request.get_json(force=True).get("text",""))
        return jsonify(segments=segments,window=window)
    except (TypeError,ValueError) as e:
        return jsonify(error=str(e)),400
