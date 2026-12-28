using System.IO;
using UnityEngine;

namespace Tavda3D
{
    public sealed partial class TavdaStudies
    {
        // HQ activates this child only while inspecting Q02-274846201.
        // Use the boulevard's vegetation parent for V, separate from the parcel collider.
        GameObject CreateVerge57(TavdaKirova row)
        {
            var parent = row.transform.Find("q02_green");
            if (!parent || parent.Find("K57-verge"))
                throw new InvalidDataException("Missing or repeated 57 Kirova verge");
            var file = Path.Combine(path,"K57-verge.json");
            var shape = JsonUtility.FromJson<Shape>(File.ReadAllText(file));
            if (shape.file != "K57-verge.bytes" || shape.materials.Length != 2)
                throw new InvalidDataException(file);
            var visual = Attach(parent,shape,false);
            visual.gameObject.SetActive(false);
            visual.transform.position = new Vector3(-1141.265686f,36.480945f,-170.424574f);
            return visual.gameObject;
        }
    }
}
