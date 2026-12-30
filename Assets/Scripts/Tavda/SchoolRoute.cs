using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
namespace Tavda3D
{
    internal sealed partial class TavdaWalk
    {
        [Serializable] public class Circuit {public Vector3[] stops;}
        static string Line(Vector3 p) => string.Format(CultureInfo.InvariantCulture,"{0:F4},{1:F4},{2:F4}",p.x,p.y,p.z);
        // Exercise the P controller continuously. Yield only after moving, never reposition at a waypoint.
        internal static IEnumerable<string> Corridor(TavdaFreeCameraController f,string dir)
        {
            var w=new TavdaWalk();
            var view=f.transform;
            var path=JsonUtility.FromJson<Circuit>(File.ReadAllText(Path.Combine(Application.streamingAssetsPath,"school40","journey.json"))).stops;
            if(path.Length<24)throw new InvalidDataException("Journey is incomplete");
            bool enabled=f.enabled;
            f.enabled=false;
            float floorMin=float.MaxValue,floorMax=float.MinValue,dist=0,maxStep=0,fall=0,climb=0;
            int tick=0;
            var report=new StringBuilder("leg,waypoint,tick,east,up,south\n");
            try {
                view.position=path[0]+Vector3.up*38;
                if(!w.Start(f))throw new InvalidDataException("Cannot start outside gate");
                Vector3 origin=w.body.transform.position;
                for(int leg=0;leg<2;leg++){
                    for(int j=0;j<path.Length;j++){
                        int k=leg==0?j:path.Length-1-j;
                        var dest=path[k];int stall=0;
                        var here=w.body.transform.position;
                        var delta=dest-here;delta.y=0;
                        float h=delta.magnitude;
                        int budget=(int)(h*55)+120;
                        while(h>.075f){
                            float yaw=Mathf.Atan2(delta.x,delta.z)*Mathf.Rad2Deg;
                            w.Advance(view,yaw,Vector3.forward,Speed,1f/30);
                            var moved=w.body.transform.position;
                            var step=moved-here;
                            float s=step.magnitude;
                            if(s>.38f || !w.body.enabled || !w.Active)throw new InvalidDataException("Discontinuity at "+Line(moved));
                            dist+=s;
                            maxStep=Mathf.Max(maxStep,Mathf.Abs(step.y));
                            floorMin=Mathf.Min(floorMin,moved.y);
                            floorMax=Mathf.Max(floorMax,moved.y);
                            if(step.y>0)climb+=step.y;else fall-=step.y;
                            tick++;
                            if(tick%18==0)report.AppendLine(leg+","+k+","+tick+","+Line(moved));
                            delta=dest-moved;delta.y=0;
                            float after=delta.magnitude;
                            if(after>h-.001f)stall++;else stall=0;
                            if(stall>25 || --budget<0){
                                var contacts=Physics.OverlapCapsule(moved+Vector3.up*.355f,moved+Vector3.up*1.46f,.47f);
                                string msg="Blocked leg "+leg+" waypoint "+k+" at "+Line(moved)+" target "+Line(dest)+" near "+string.Join(",",Array.ConvertAll(contacts,x=>x.name));
                                throw new InvalidDataException(msg);
                            }
                            here=moved;h=after;
                        }
                        report.AppendLine(leg+","+k+","+tick+","+Line(here));
                        if((leg==0&&(k==0||k==2||k==5||k==9||k==12||k==15||k==17||k==22||k==24||k==27||k==29)) ||
                           (leg==1&&(k==0||k==4||k==11||k==17||k==21||k==23||k==29))){
                            int next=Mathf.Clamp(k+(leg==0?1:-1),0,path.Length-1);
                            var look=path[next]-here;look.y=0;
                            if(k==0 && leg==1)look=new Vector3(4.24f,0,-14.55f);
                            if(k==29 && leg==0)look=new Vector3(6,0,-17);
                            view.rotation=Quaternion.LookRotation(look.normalized+Vector3.down*.035f);
                            yield return $"foot-{leg}-{k:00}";
                        }
                    }
                }
                float drift=Vector3.Distance(origin,w.body.transform.position);
                if(dist<2100 || dist>2240 || drift>.16f)throw new InvalidDataException("Walking loop failed, "+dist+" m return "+drift);
                Debug.Log(string.Format(CultureInfo.InvariantCulture,"[School40] Walk complete {0:F2} m, {1} ticks, range {2:F3}–{3:F3} m, max vertical {4:F3} m, drift {5:F4} m",dist,tick,floorMin,floorMax,maxStep,drift));
            }
            finally{
                w.Stop();f.enabled=enabled;
                File.WriteAllText(Path.Combine(dir,"foot.csv"),report.ToString());
            }
        }
    }
}
