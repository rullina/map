// QA only. Called explicitly inside SchoolCameraReview.Exercise. No runtime registration.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace Tavda3D
{
    internal static class R28Probe
    {
        static void Need(bool pass, string message)
        {
            if (!pass) throw new InvalidDataException("[R28] " + message);
        }

        static bool Live(Component c) => c && c.gameObject.activeInHierarchy;
        static bool Draw(Renderer r) => Live(r) && r.enabled && !r.forceRenderingOff;
        static Mesh MeshOf(Component c) => c.GetComponent<MeshFilter>().sharedMesh;
        static bool Has(string job) => typeof(R28Probe).Assembly.GetType("Tavda3D.School41" + job) != null;

        static int Faces(Mesh mesh) => Enumerable.Range(0,mesh.subMeshCount).Sum(i => (int)mesh.GetIndexCount(i)/3);

        static void Solids(Transform root, int expected, int faces)
        {
            var active = root.GetComponentsInChildren<Collider>(true).Where(c => Live(c) && c.enabled).ToArray();
            Need(active.Length == expected && active.All(c => c is MeshCollider m && m.sharedMesh && !c.isTrigger),
                root.name + " active colliders " + active.Length + " expected " + expected);
            if (faces < 0) return;
            int n = active.Cast<MeshCollider>().Sum(c => Faces(c.sharedMesh));
            Need(n == faces, root.name + " collider faces " + n + " expected " + faces);
        }

        static void Unique(Transform root)
        {
            var seen = new HashSet<(Mesh,Matrix4x4)>();
            var names = new HashSet<(Transform,string)>();
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true).Where(Draw))
            {
                var m = MeshOf(r);
                Need(m && seen.Add((m,r.transform.localToWorldMatrix)), root.name + " repeated mesh at " + r.name);
                if (r.name.Contains("R1") || r.name.Contains("R2") || r.name.Contains("R09"))
                    Need(names.Add((r.transform.parent,r.name)), "repeated job child " + r.name);
                var group = r.GetComponentInParent<LODGroup>(true);
                if (!group) continue;
                var levels = group.GetLODs();
                Need(group.enabled && levels.Sum(l => l.renderers.Count(x => x == r)) == 1,
                     "unregistered or repeated LOD member " + r.name);
                if (r.name == "School car trim")
                    Need(levels[0].renderers.Contains(r) &&
                         levels[0].renderers.Contains(r.transform.parent.GetComponent<MeshRenderer>()), "detached trim");
            }
        }

        static void Layer(Transform root,string job,string path,bool visible)
        {
            if (!Has(job)) return;
            var t = root.Find(path);
            Need(t && !t.GetComponentInChildren<Collider>(true), job + " missing or physical " + path);
            var views = t.GetComponentsInChildren<MeshRenderer>(true);
            Need(views.Length > 0 && views.All(r => Draw(r) == visible), job + " eligibility " + path);
            if (job=="R17" || job=="R19") {
                var levels = t.GetComponent<LODGroup>().GetLODs();
                Need(levels.Length == 2 && views.Length == 2 && levels.All(l => l.renderers.Length == 1) &&
                     levels[0].renderers[0] != levels[1].renderers[0], job + " near/far");
            }
            if (job=="R09" || job=="R16" || job=="R20" || job=="R23" || job=="R25")
                Need(views.All(r => r.GetComponent<LODGroup>()), job + " detached LOD");
        }

        static void Check(TavdaWorldBootstrap w, string key, int floor, int frame, bool b, bool v)
        {
            bool main = frame == 0, july = frame == 2, sep = frame == 5, cars = main || sep;
            var root = w.ActiveGroup;
            var yard = w.ActiveTile.Find("q01_vegetation");
            var grove = yard.Find("School grove");
            var gate = yard.Find("plants-gate");
            var crowns=gate.Find("July verge canopy");
            Need(crowns && Live(crowns)==(v&&july) &&
                crowns.GetComponentsInChildren<MeshRenderer>(true).Length==7 &&
                !crowns.GetComponentInChildren<Collider>(true), "July canopy or collider");
            var verge = gate.Find("R04 July verge");
            var grass = gate.Find("R16 July grass");
            Need(grass && verge && Live(grass)==(v&&july) && Live(verge)==(v&&july), "July verges");
            var approach=root.Find("Q16/q16_ground/School41 R08 approach");
            Need(approach && !approach.GetComponent<Collider>(), "Crossing connection");
            var store=root.Find("Q16/q16_46/Ленина, 46 · фасад");
            Need(store && MeshOf(store).vertexCount==50068, "R07 storefront");
            Need(root.GetComponentsInChildren<Transform>(true).Count(o=>o.name=="R27 mapped edge 93323550")==1,"R27 seam");

            var strip = yard.Find("plants-strip");
            var opt = w.ActiveTile.Find("q01_optional");
            var cleared = opt.Find("parking-clear");
            var shop = root.Find("Q16/Q16-128848227");
            Need(w.Studies.Enabled == (frame >= 0) && w.Studies.Current == (frame < 0 ? 2 : frame), "study");
            Need(Live(grove) == (v && !sep) && Live(gate) == (v && july) &&
                 Live(strip) == (v && cars) && Live(gate.Find("U46 pollard 2020-07")) == (v && july),
                 "grove / pollard lifetime");
            Need(Draw(yard.GetComponent<MeshRenderer>()) == (v && !sep) && !Draw(gate.GetComponent<MeshRenderer>()) &&
                 Draw(strip.GetComponent<MeshRenderer>()) == (v && sep) &&
                 Draw(strip.Find("School-canopy").GetComponent<MeshRenderer>()) == (v && sep), "dated renderers");
            Need(yard.GetComponent<MeshCollider>().enabled == (frame < 0), "old tree collider");
            Solids(yard, v ? 1 : 0, !v ? 0 : july ? 3477 : cars ? 4028 : 4218);
            if (Live(grove))
            {
                var timber = MeshOf(grove.Find("Timber"));
                Need(timber.GetIndexCount(0) == (july ? 62724 : 145872), "dated timber indices");
                if (Has("R15") && key == "03-grove" && main && b) {
                    var p = timber.vertices;
                    Need(p[0].y>.85f && p[1996].y>.875f && p[4196].y>.925f,"unchanged root collars");
                }
                // Cold start after a distant camera. Check removal and restoration at the same eye.
                int count = grove.Cast<Transform>().Count(t => Live(t) && t.name.StartsWith("School plant "));
                var far = MeshOf(grove.Find("Distant grove")).GetIndexCount(0);
                Need(count <= 16, "near budget");
                if (key == "07-shrubs" || key == "across-entry")
                {
                    bool across = key == "across-entry";
                    Need(count == (across ? 1 : july ? 0 : 16) &&
                         far == (across ? (july ? 883308 : 1059096) : (july ? 887730 : 995754)), "near/far mismatch");
                    if (across) Need(Live(grove.Find("School plant 129")), "lost line 129");
                }
            }
            Need(Draw(opt.GetComponent<MeshRenderer>()) == (b && !cars && !july) &&
                 Live(opt.Find("School car fittings")) == (b && !cars && !july) &&
                 Draw(cleared.GetComponent<MeshRenderer>()) == (b && (cars || july)) &&
                 Draw(opt.Find("Entrance flowers").GetComponent<MeshRenderer>()) == b, "optional ownership");
            Need(opt.GetComponent<MeshCollider>().enabled == (!cars && !july), "old car collider");
            int n = !b || !cars ? 0 : sep ? 7 : 6;
            Solids(opt,b ? n+1 : 0,!b ? 0 : (cars || july) ? 560+4300*n : 3512);
            Need(opt.GetComponentsInChildren<MeshRenderer>(true).Count(r => r.name=="School car trim" && Draw(r))
                 == (n>0 ? 6 : 0), "trim count");
            Need(Live(shop) == main && Live(root.Find("Q16/Park-entrance/Kerb")) == (frame>=0), "shop / kerb");
            Solids(shop,main ? 1 : 0,main ? 1190 : 0);
            bool exterior = floor == 0;
            Solids(w.ActiveTile.Find("q01_g1_school1"),exterior ? 1 : 0,exterior ? 12535 : 0);
            Solids(w.ActiveTile.Find("q01_static_details"),1,11934);
            Solids(w.ActiveTile.Find("q01_ground"),1,-1);
            Solids(w.ActiveTile.Find("q01_roads_seams_nw"),0,0);
            Solids(root.Find("Q05/q05_context"),1,1610);
            Solids(root.Find("Q16/q16_46"),1,154);
            Solids(root.Find("Q16/q16_ground"),0,0);
            foreach (string area in new[]{"Q01","Q05/q05_context","Q05/q05_sites","Q05/q05_garden",
                                           "Q16/q16_ground","Q16/q16_46","Q16/Q16-128848227"})
                Unique(root.Find(area));
            var q06 = w.Neighborhoods.Single(nh => nh.Cell=="Q06");
            Need(q06.Current.activeInHierarchy != q06.Original.activeInHierarchy,"Q06 overlap");
            if (key=="lenina-6" && v && b) {
                var trees = root.Find("Q06/Q06 studied/Retained q06_optional.bytes/Corridor trees");
                Need(Live(trees) && trees.GetComponentsInChildren<LODGroup>().Length==145,"Q06 trees");
                Unique(trees);
            }
            Layer(root,"R09","Q01/q01_g1_school1/R09 entrance",exterior);
            Layer(root,"R09","Q01/q01_optional/R09 pull fittings",b && exterior);
            Layer(root,"R10","Q01/q01_g1_school1/School entrance canopy R10",exterior);
            Layer(root,"R11","Q01/q01_g1_school1/R11 main street eaves",exterior);
            Layer(root,"R16","Q01/q01_ground/R16 school verge",v);
            Layer(root,"R17","Q01/q01_optional/School41 R17 bed margins",b);
            if (Has("R17"))
                Need(MeshOf(opt).GetIndexCount(15)+MeshOf(opt).GetIndexCount(16)+
                     MeshOf(cleared).GetIndexCount(5)+MeshOf(cleared).GetIndexCount(6)==0,"retained bed duplicate");
            Layer(root,"R18","Q01/q01_g1_school1/R18 street fence",exterior);
            Layer(root,"R19","Q01/q01_vegetation/School grove/R19 yard foliage",v && !sep);
            Need(Faces(MeshOf(yard)) == (Has("R19") ? 4560 : 5760),"retained yard faces");
            var shell = w.ActiveTile.Find("q01_g1_school1");
            if (Has("R18")) Need(MeshOf(shell).GetIndexCount(9)==6682*3 &&
                 shell.Find("School east gate ironwork"),"street fence cut or latch order");
            if (Has("R10")) Need(MeshOf(shell).GetIndexCount(33)==3,"retained canopy duplicate");
            Layer(root,"R20","Q01/q01_static_details/R20 873129311 folded fence",true);
            Layer(root,"R22","Q05/q05_context/Midway opening study/R22 entrance metalwork",true);
            Layer(root,"R25","Q16/q16_ground/School41 R25 crossing lawn",v);
            if (typeof(TavdaStudies).GetNestedType("School41R24",System.Reflection.BindingFlags.NonPublic)!=null) {
                var pane = shop.GetComponentsInChildren<MeshRenderer>(true).Single();
                Need(Draw(pane)==main && MeshOf(pane).subMeshCount==44 && pane.sharedMaterials.Length==44,
                     "shop ownership or entrance fallback");
            }
            Layer(root,"R23","Q16/q16_46/Ленина, 46 · фасад/R23 · Ленина, 46 · примыкания",true);
        }

        internal static IEnumerator Run(TavdaWorldBootstrap world, IEnumerable<TavdaTeleportPoint> poses)
        {
            var f = Camera.main.GetComponent<TavdaFreeCameraController>();
            int leaks = 0, greens = 0, steps = 0;
            IEnumerable<string> keys = new[]{"shop-48","07-shrubs","across-entry","03-grove","04-porch","11-stems",
                "gate-west","trim-dark-profile","u46-pollard-return","12-classroom","lenina-5","lenina-6","lenina-7","school-block"};
            if (Environment.GetCommandLineArgs().Contains("-r28all"))
                keys = keys.Concat(poses.Select(p => p.Name).Where(n => n.StartsWith("r",StringComparison.Ordinal) && n.Length>3 && char.IsDigit(n[1]) && char.IsDigit(n[2]) && n[3]=='-'));
            foreach (string key in keys)
            {
                var p = poses.Single(x=>x.Name==key);
                f.MoveTo(p);
                foreach (var (frame,b,v) in new[]{(0,true,true),(0,true,false),(2,true,true),(2,true,false),(2,false,true),
                    (-1,true,true),(-1,true,false),(-1,false,true),(5,true,true),(5,true,false),(5,false,true),(0,false,true),(0,true,true)})
                {
                    world.showIllustrativeDetails=b;
                    world.showVegetation=v;
                    world.SetStudy(frame>=0,frame<0 ? 2 : frame);
                    yield return null;
                    yield return new WaitForEndOfFrame();
                    string tag = $"{key} frame={frame} B={b} V={v}";
                    Need(Vector3.Distance(f.transform.position,p.Position)<.002f,tag+" pose");
                    try { Check(world,key,p.StudyFloor,frame,b,v); }
                    catch(Exception e) { throw new InvalidDataException(tag,e); }
                    bool shade = Shader.GetGlobalFloat("_SchoolCourt")>.5f;
                    if (shade != (b && (frame==0 || frame==5))) {
                        if (++leaks <= 2) Debug.LogWarning("[R28] contact mismatch "+tag);
                    }
                    if (!v && key=="lenina-6")
                    {
                        foreach (string path in new[]{"Q16/q16_ground/Q16 canopy preview","Q05/q05_sites/Corridor trees",
                            "Q05/q05_garden/Corridor trees","Q06/Q06 studied/Retained q06_optional.bytes/Corridor trees"}) {
                            var group = world.ActiveGroup.Find(path);
                            Need(group, "missing tree group " + path);
                            if (group.GetComponentsInChildren<MeshRenderer>(true).Any(Draw)) {
                                greens++;
                                if (frame==0) Debug.LogWarning("[R28] V off "+path);
                            }
                        }
                    }
                    steps++;
                }
            }
            Need(leaks+greens==0,$"contact mismatch {leaks}/{steps}, V off active tree groups {greens}");
            Debug.Log("[R28] checks "+steps);
        }
    }
}
