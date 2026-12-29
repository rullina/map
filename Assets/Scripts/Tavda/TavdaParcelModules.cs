using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // Swap only the selected faces of shared Pushkina and East modules.
    public sealed partial class TavdaStudies
    {
        [Serializable] class Remainder
        {
            public string target,file;
            public float[] origin;
            public int triangles,physical,previousFaces,previousSolid;
        }

        sealed class ParcelPart
        {
            public MeshRenderer visual,canopy;
            public MeshCollider solid;
            public GameObject remainder;

            public void Set(bool replacing)
            {
                if (!replacing) remainder.SetActive(false);
                visual.enabled=!replacing;
                if (canopy) canopy.enabled=!replacing;
                solid.enabled=!replacing;
                if (replacing) remainder.SetActive(true);
            }
        }

        readonly Dictionary<int,List<ParcelPart>> parcelParts=new();
        Shader parcelLit,parcelTri;
        Dictionary<string,Material> parcelMaterials;
        List<Mesh> parcelMeshes;

        void PrepareParts(int index)
        {
            if (parcelParts.ContainsKey(index)) return;
            var parcel=parcels[index];
            bool east=parcel.cell=="Q04";
            if (parcel.frame!=0 || parcel.epoch!="2024-09" || parcel.retained?.Length!=(east ? 2 : 3) ||
                (east && (parcel.id!="Q04-128848219" || world.East==null || world.East.Lots.ContainsKey(128848219))))
                throw new InvalidDataException("Wrong shared sources for "+parcel.id);
            var parts=new List<ParcelPart>();
            var sources=east ? new HashSet<string> {
                "Q04/East studies/Retained q04_homes.bytes","Q04/East studies/Retained q04_details.bytes" } :
                new HashSet<string> {
                "Q01/q01_g3_ne_row","Q01/q01_static_details","Q01/q01_vegetation/plants-strip" };
            try
            {
                foreach (var piece in parcel.retained)
                {
                    var source=district.Find(piece.target);
                    if (!source || !sources.Remove(piece.target) ||
                        Vector3.Distance(source.position,Point(piece.origin))>.0005f ||
                        source.GetComponent<MeshFilter>().sharedMesh.triangles.Length!=3*piece.previousFaces ||
                        source.GetComponent<MeshCollider>().sharedMesh.triangles.Length!=3*piece.previousSolid)
                        throw new InvalidDataException("Wrong layer for "+piece.file);
                    var data=TavdaQuarterMesh.Read(FilePath(piece.file),piece.triangles);
                    var retained=TavdaQuarterMesh.InstantiatePart(data,source,Path.GetFileNameWithoutExtension(piece.file),
                        source.position,parcelLit,parcelTri,parcelMaterials,parcelMeshes,true);
                    retained.SetActive(false);
                    var canopy=source.Find("School-canopy");
                    parts.Add(new ParcelPart { visual=source.GetComponent<MeshRenderer>(),
                        canopy=canopy ? canopy.GetComponent<MeshRenderer>() : null,
                        solid=source.GetComponent<MeshCollider>(),remainder=retained });
                    if (retained.GetComponent<MeshCollider>().sharedMesh.triangles.Length!=3*piece.physical)
                        throw new InvalidDataException("Wrong collision mask for "+piece.file);
                }
                parcelParts.Add(index,parts);
            }
            catch
            {
                foreach (var part in parts) UnityEngine.Object.Destroy(part.remainder);
                throw;
            }
        }

        void SwapParts(int index,bool replacing)
        {
            if (parcelParts.TryGetValue(index,out var parts))
                foreach (var part in parts) part.Set(replacing);
        }

        internal bool PartsMatch(int index)
        {
            if (!parcelParts.TryGetValue(index,out var parts))
                return !Selected(index) || parcels[index].retained==null || parcels[index].retained.Length==0;
            bool current=Selected(index);
            foreach (var part in parts)
            {
                if (part.remainder.activeSelf!=current) return false;
                // Several inactive inspections can share a source with the current one.
                bool masked=ActiveParcel>=0 && parcels[ActiveParcel].cell==parcels[index].cell;
                if (part.visual.enabled==masked || part.solid.enabled==masked ||
                    (part.canopy && part.canopy.enabled==masked)) return false;
            }
            return true;
        }
    }
}
