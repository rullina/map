using System;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // Ground-only cells. Keep the original district unchanged until explicitly inspected.
    public sealed partial class TavdaStudies
    {
        [Serializable] class ParcelIndex { public Parcel[] objects; }
        [Serializable] class Parcel
        {
            public string id,cell,address,epoch;
            public float[] world_xyz,front_eye,target;
            public float verticalFov;
            public Shape glb,collision;
        }
        Parcel[] parcels=Array.Empty<Parcel>();
        Transform district;
        GameObject[] lots;
        public int ActiveParcel { get; private set; } = -1;
        public int ParcelCount => parcels.Length;
        public string ParcelName(int index) => parcels[index].address+"  /  "+parcels[index].epoch;

        void ReadParcels(Transform group)
        {
            district=group;
            parcels=JsonUtility.FromJson<ParcelIndex>(File.ReadAllText(Path.Combine(path,"parcels.json"))).objects;
            lots=new GameObject[parcels.Length];
        }
        void HideParcel()
        {
            if (ActiveParcel<0) return;
            lots[ActiveParcel].SetActive(false);
            ActiveParcel=-1;
        }
        public TavdaTeleportPoint InspectParcel(int index)
        {
            var parcel=parcels[index];
            if (!lots[index])
            {
                var tile=district.Find(parcel.cell);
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
            Select(true,0);
            ActiveParcel=index;
            lots[index].SetActive(true);
            Physics.SyncTransforms();
            return new TavdaTeleportPoint { Name=ParcelName(index),Position=Point(parcel.front_eye),
                LookTarget=Point(parcel.target),VerticalFieldOfView=parcel.verticalFov>0 ? parcel.verticalFov : 46 };
        }
    }
}
