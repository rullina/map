using System;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // Keep the original district unchanged until explicitly inspected.
    public sealed partial class TavdaStudies
    {
        [Serializable] class ParcelIndex { public Parcel[] objects; }
        [Serializable] class Parcel
        {
            public string id,cell,address,epoch;
            public float[] world_xyz,front_eye,target;
            public float verticalFov;
            public int replaces,frame;
            public Shape glb,collision;
        }
        Parcel[] parcels=Array.Empty<Parcel>();
        Transform district;
        TavdaKirova street;
        GameObject[] lots;
        public int ActiveParcel { get; private set; } = -1;
        public int ParcelCount => parcels.Length;
        public string ParcelName(int index) => parcels[index].address+"  /  "+parcels[index].epoch;

        void ReadParcels(Transform group,TavdaKirova row)
        {
            district=group;
            street=row;
            parcels=JsonUtility.FromJson<ParcelIndex>(File.ReadAllText(Path.Combine(path,"parcels.json"))).objects;
            lots=new GameObject[parcels.Length];
        }
        // Historical 59 belongs to the dated street, independently of the 57 inspection.
        Transform CreateHistorical59(TavdaKirova.Site fallback)
        {
            var file=Path.Combine(path,"fire59.json");
            if (!File.Exists(file))
                return street.AddHistorical(FilePath("historical-59.bytes"),fallback);
            var parcel=JsonUtility.FromJson<Parcel>(File.ReadAllText(file));
            if (parcel.replaces!=274846205 || parcel.epoch!="2019-06" || parcel.cell!="Q02")
                throw new InvalidDataException("Unexpected 59 Kirova observation");
            var lot=new GameObject("2019 Q02 274846205");
            lot.SetActive(false);
            lot.transform.SetParent(street.transform,false);
            lot.transform.position=Point(parcel.world_xyz);
            Attach(lot.transform,parcel.glb,false);
            Attach(lot.transform,parcel.collision,true,true);
            return lot.transform;
        }

        void HideParcel()
        {
            if (ActiveParcel<0) return;
            lots[ActiveParcel].SetActive(false);
            int previous=parcels[ActiveParcel].replaces;
            if (previous!=0) street.Lots[previous].gameObject.SetActive(true);
            ActiveParcel=-1;
        }
        public TavdaTeleportPoint InspectParcel(int index)
        {
            var parcel=parcels[index];
            if (!lots[index])
            {
                var tile=parcel.replaces==0 ? district.Find(parcel.cell) : street.Lots[parcel.replaces].parent;
                if (!tile) throw new InvalidDataException(parcel.cell);
                var lot=new GameObject(parcel.id);
                lot.SetActive(false);
                lot.transform.SetParent(tile,false);
                lot.transform.position=Point(parcel.world_xyz);
                try
                {
                    Attach(lot.transform,parcel.glb,false);
                    Attach(lot.transform,parcel.collision,true,true);
                }
                catch
                {
                    UnityEngine.Object.Destroy(lot);
                    throw;
                }
                lots[index]=lot;
            }
            Select(true,parcel.frame);
            if (parcel.replaces!=0) street.Lots[parcel.replaces].gameObject.SetActive(false);
            ActiveParcel=index;
            lots[index].SetActive(true);
            Physics.SyncTransforms();
            return new TavdaTeleportPoint { Name=ParcelName(index),Position=Point(parcel.front_eye),
                LookTarget=Point(parcel.target),VerticalFieldOfView=parcel.verticalFov>0 ? parcel.verticalFov : 46 };
        }
    }
}
