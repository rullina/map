"""Static contract probes for the current Tavda loader and URP resource.

These check scoped source expressions, not compiled code. Review equivalent rewrites.
"""
import re


def sources(root):
    scripts = root / "Assets/Scripts/Tavda"
    files = [
        scripts / "TavdaStudies.cs", scripts / "TavdaParcels.cs",
        root / "Assets/Resources/FieldSurface.shader",
        root / "ProjectSettings/ProjectSettings.asset"]
    for path in (scripts/"TavdaN2Birch.cs", scripts/"TavdaVerge57.cs", scripts/"TavdaWorldBootstrap.cs",
                 scripts/"TavdaDaylight.cs", scripts/"TavdaParcelModules.cs",
                 root/"Assets/Shaders/TavdaDaylight.hlsl"):
        if path.is_file():
            files.append(path)
    return files


def read_sources(root):
    return {p.name: p.read_text("utf-8-sig") for p in sources(root)}


def has_panes(files):
    return any("_TAVDA_PANE" in compact(files[f]) for f in ("FieldSurface.shader", "TavdaStudies.cs"))


def compact(source):
    # Preserve quoted strings, remove comment decoys.
    token = r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/'
    source = re.sub(token, lambda m: " " if m[0].startswith("/") else m[0], source, flags=re.S)
    return re.sub(r"\s+", "", source)


def block(text, signature):
    start = text.find(signature)
    if start < 0:
        return ""
    first = text.find("{", start)
    depth = 0
    for i in range(first, len(text)):
        depth += (text[i] == "{") - (text[i] == "}")
        if not depth:
            return text[first+1:i]
    return ""


def review(files):
    issues = []

    def expect(where, body, *tokens):
        for token in tokens:
            if compact(token) not in body:
                issues.append(f"{where} missing {token}")

    if re.findall(r"(?m)^\s*m_ActiveColorSpace:\s*(\d+)\s*$",
                  files["ProjectSettings.asset"]) != ["1"]:
        issues.append("ProjectSettings expected Linear (1)")

    loader = compact(files["TavdaStudies.cs"])
    parcels = compact(files["TavdaParcels.cs"])
    shader = compact(files["FieldSurface.shader"])
    expect("Build", block(loader, "voidBuild("), 'surface=Resources.Load<Shader>("FieldSurface");',
           'Path.Combine(path,"index.json")')
    expect("Surface", block(loader, "classSurface{"), "public string name,albedo,normal;",
           "public float rough,metallic,cutoff;", "public bool both,leaf;", "public int indices;")
    expect("Picture", block(loader, "Texture2DPicture("),
           'string key=file+"|"+linear;', "images.TryGetValue(key,out var before)",
           "new Texture2D(2,2,TextureFormat.RGBA32,true,linear)",
           "tex.LoadImage(File.ReadAllBytes(FilePath(file,true)),true)", "images.Add(key,tex);")
    finish = block(loader, "MaterialFinish(")
    expect("Finish", finish, "new Material(surface)",
           'm.SetTexture("_BaseMap",Picture(s.albedo,false));',
           'm.SetTexture("_Normal",Picture(s.normal,true));', 'm.SetFloat("_Relief",1);',
           'm.SetVector("_Vertical",new Vector4(shape.low[1],1/Mathf.Max(.05f,shape.high[1]-shape.low[1]),0,0));')
    for prop, expression in {"Cull": "s.both?0:2", "Leaf": "s.leaf?1:0", "Cutoff": "s.cutoff",
                             "Metallic": "s.metallic", "Roughness": "s.rough"}.items():
        expect("Finish", finish, f'm.SetFloat("_{prop}",{expression});')
    expect("Layout", block(loader, "VertexAttributeDescriptor[]Layout="),
           ",".join(f"new VertexAttributeDescriptor(VertexAttribute.{name},VertexAttributeFormat.{kind},{n})"
                    for name, kind, n in (("Position", "Float32", 3), ("Normal", "Float32", 3),
                                          ("Color", "UNorm8", 4), ("TexCoord0", "Float32", 2))))
    expect("Attach", block(loader, "MeshRendererAttach("),
           "if(!collisionOnly)materials[i]=Finish(info,s);",
           "if(collisionOnly){part.AddComponent<MeshCollider>().sharedMesh=mesh;return null;}",
           "if(solid)part.AddComponent<MeshCollider>().sharedMesh=mesh;",
           "renderer.sharedMaterials=materials;", "mesh.SetVertexBufferData(data,16,0,n*36);")
    expect("Model", block(loader, "voidModel("), "Attach(model.transform,s.mesh,s.solid);",
           "Attach(model.transform,s.mesh.lower.AsShape(),false);")
    inspect = "TavdaTeleportPointInspectParcel("
    prepare = "voidPrepareParcel("
    if prepare in parcels:
        expect("InspectParcel", block(parcels, inspect), "if(Together(index,i))PrepareParcel(i);")
        expect("PrepareParcel", block(parcels, prepare), "if(modular)PrepareParts(index);")
        expect("PrepareParts", compact(files.get("TavdaParcelModules.cs", "")),
               "TavdaQuarterMesh.Read(FilePath(piece.file),piece.triangles)")
    for method in ("TransformCreateHistorical59(", prepare if prepare in parcels else inspect):
        expect(method, block(parcels, method), "Attach(lot.transform,parcel.glb,false);",
               "Attach(lot.transform,parcel.collision,true,true);")

    props = block(shader, "Properties{")
    for prop, kind in {"BaseMap": '2D)="white"', "Normal": '2D)="bump"', "Vertical": "Vector)",
                       "Cutoff": "Range(0,1))=0", "Roughness": "Range(0,1))", "Metallic": "Range(0,1))",
                       "Relief": "Float)=0", "Cull": "Float)", "Leaf": "Float)"}.items():
        if not re.search("_" + prop + r'\("[^"]*",' + re.escape(kind), props):
            issues.append(f"Properties _{prop} expected {kind}")
    expect("SubShader", shader, 'Shader"Tavda3D/URP/FieldSurface"', "Cull[_Cull]", "ZWrite On",
           "TEXTURE2D(_BaseMap);SAMPLER(sampler_BaseMap);", "TEXTURE2D(_Normal);SAMPLER(sampler_Normal);")
    extra = ""
    if has_panes(files):
        extra = "half4 _HorizonColor,_GroundColor;float4 _SunDir;float _SolarPreview;"
        guard = block(loader, "staticboolReflectsSky(")
        expected = ('if(s.leaf||s.both||s.cutoff!=0)return false;'
                    'return(shape.file=="K59-274846205.bytes"&&s.name=="K59 Glass")||'
                    '(shape.file=="Q02-274846201.bytes"&&'
                    '(s.name=="K57 Glaze0"||s.name=="K57 Glaze1"||s.name=="K57 Glaze2"));')
        if guard != compact(expected):
            issues.append("ReflectsSky selection changed")
        expect("Finish", finish, "if(ReflectsSky(shape,s)){panes.Add(m);ApplyPaneSky(m);}")
        expect("BindPaneSky", block(loader, "voidBindPaneSky("),
               "paneSky=sky;foreach(var pane in panes)ApplyPaneSky(pane);")
        sky = block(loader, "voidApplyPaneSky(")
        expect("ApplyPaneSky", sky, 'if(!paneSky){pane.DisableKeyword("_TAVDA_PANE");return;}',
               'pane.EnableKeyword("_TAVDA_PANE");')
        for name, kind in (("Daylight", "Texture"), ("HorizonColor", "Color"),
                           ("GroundColor", "Color"), ("SunDir", "Vector"), ("SolarPreview", "Float")):
            expect("ApplyPaneSky", sky, f'pane.Set{kind}("_{name}",paneSky.Get{kind}("_{name}"));')
            expect("Properties", props, "_"+name+"(")
        expect("WorldBootstrap", compact(files.get("TavdaWorldBootstrap.cs", "")),
               "Daylight.SkyChanged+=()=>Studies?.BindPaneSky(sky);", "studies.BindPaneSky(sky);")
        expect("Daylight callback", compact(files.get("TavdaDaylight.cs", "")), "SkyChanged?.Invoke();")
        expect("Pane shader", shader, "#pragma multi_compile_local_fragment _ _TAVDA_PANE",
               '#if defined(_TAVDA_PANE)TEXTURE2D(_Daylight);SAMPLER(sampler_Daylight);'
               '#include "../Shaders/TavdaDaylight.hlsl"#endif')
        expect("Pane color", block(shader, "half4Daylight("), "else{#if defined(_TAVDA_PANE)",
               "TavdaSkyRadiance(reflected,1+8*_Roughness);",
               "lit=lerp(backing,environment,reflectance);#else")
        expect("Pane environment", compact(files.get("TavdaDaylight.hlsl", "")),
               "half3 TavdaSkyRadiance(float3 d,float mipBias)", "SAMPLE_TEXTURE2D_LOD(_Daylight,")
    edges = "_GrassEdge" in shader or "MatchFrontGrass(" in loader
    fields = "_Vertical,_GrassEdge;" if edges else "_Vertical;"
    if edges:
        expect("Verge taper", finish, 'shape.file=="K63-274846219.bytes"&&s.name=="K63 Parcel"',
               'm.SetVector("_GrassEdge",new Vector4(43f,3.47f,.18f,1.35f));')
        expect("Verge taper", block(shader, "half4Daylight("), "if(_GrassEdge.x>0)",
               "abs(i.uv.y*_GrassEdge.x-_GrassEdge.y)", "smoothstep(_GrassEdge.z,_GrassEdge.w,metres)",
               "albedo*=lerp(half3(.47h,.70h,.55h),half3(1,1,1),blend);")
        expect("Street grass", block(loader, "voidMatchFrontGrass("),
               's.file=="K65-274846224.bytes"', 's.file!="K67-274846228.bytes"',
               'west?"65 Lawn":"67 | Turf"', 'front=3*(west?51:408);',
               'garden.indexStart+=front;', 'garden.indexCount-=front;',
               'TavdaGround.Create("terrain_grass")', 'grass.SetTexture("_Coverage",Texture2D.blackTexture);')
        expect("Street grass", block(loader, "MeshRendererAttach("),
               "if(!collisionOnly)MatchFrontGrass(s,mesh,ref materials);")
    expect("UnityPerMaterial", shader, "CBUFFER_START(UnityPerMaterial)float4 " + fields +
           extra + "half _Cutoff,_Leaf,_Relief,_Roughness,_Metallic,_Cull;CBUFFER_END")
    if "TavdaN2Birch.cs" in files or "ReplaceN2Visual(" in loader:
        expect("Build", block(loader, "voidBuild("), "ReplaceN2Visual(row);")
        tree = block(compact(files.get("TavdaN2Birch.cs", "")), "voidReplaceN2Visual(")
        expect("ReplaceN2Visual", tree, 'Path.Combine(path,"N2-birch.json")',
               "Attach(parent,shape,false);", "mesh==collider", "collider.GetIndexCount(0)!=1920*3",
               "mesh.SetTriangles(crown,4,false);", "mesh.SetTriangles(trunk,5,false);")
    expect("Vertex", block(shader, "structVertex{"), "half4 tint:COLOR;", "float2 uv:TEXCOORD0;")
    expect("Project", block(shader, "VaryProject("), "o.uv=v.uv;",
           "o.tint=half4(SRGBToLinear(v.tint.rgb),saturate((v.p.y-_Vertical.x)*_Vertical.y));")
    expect("Cut", block(shader, "voidCut("),
           "if(_Cutoff>.001h)clip(SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv).a-_Cutoff);")
    expect("Depth", block(shader, "half4Depth("), "Cut(i);return 0;")
    for mode, vertex, fragment in (("UniversalForwardOnly", "Project", "Daylight"),
                                   ("ShadowCaster", "Shadow", "Depth"), ("DepthOnly", "Project", "Depth")):
        passes = [p for p in shader.split("Pass{")[1:] if f'"LightMode"="{mode}"' in p]
        if len(passes) != 1:
            issues.append(f"{mode} expected one pass")
        else:
            expect(mode, passes[0], "#pragmavertex"+vertex+"#", "#pragmafragment"+fragment)
    expect("Shadow", block(shader, "VaryShadow("), "Vary o=Project(v);", "if(_Cull==0&&dot(dir,n)<0)n=-n;")
    day = block(shader, "half4Daylight(")
    expect("Daylight", day, "half4 tex=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv);",
           "clip(tex.a-_Cutoff);", "normalize(i.normal)*IS_FRONT_VFACE(facing,1,-1)",
           "if(_Relief>.001h)", "SAMPLE_TEXTURE2D(_Normal,sampler_Normal,i.uv).rgb*2-1",
           "(t*bump.x+v*bump.y)*d*_Relief", "if(_Leaf>.5h)", "half smooth=1-_Roughness;", "lerp(.038h,albedo,_Metallic)",
           "half3 albedo=i.tint.rgb*tex.rgb;",
           "#if defined(UNITY_COLORSPACE_GAMMA)tex.rgb=SRGBToLinear(tex.rgb);"
           "indirect=SRGBToLinear(indirect);energy=SRGBToLinear(energy);#endif",
           "#if defined(UNITY_COLORSPACE_GAMMA)lit=LinearToSRGB(lit);#endif")
    if day.count("SRGBToLinear(") != 3 or day.count("LinearToSRGB(") != 1:
        issues.append("Daylight unexpected color conversion count")
    if "TavdaVerge57.cs" in files:
        expect("Verge", compact(files["TavdaVerge57.cs"]), "Attach(parent,shape,false)",
               "visual.gameObject.SetActive(false);", 'shape.file!="K57-verge.bytes"')
        expect("Verge loader", loader, "verge57=CreateVerge57(row);")
        expect("Verge selection", parcels, 'SelectVerge(parcel.id=="Q02-274846201");')
    return issues
