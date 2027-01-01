using UnityEngine;

namespace Glika.Summoners
{
    /// <summary>Lightweight procedural creature rig for idle, locomotion, attack, hit, cast and summon.</summary>
    public sealed class GuardianProceduralAnimator : MonoBehaviour
    {
        private Transform head, armL, armR, leg0, leg1, leg2, leg3, tail;
        private string creatureId;
        private float phase, attack, hit, cast, summon;
        private Vector3 summonStartScale;
        private Quaternion baseRotation;
        private bool summoned;

        public void Initialize(string id)
        {
            creatureId=id;
            baseRotation=transform.localRotation;
            head=transform.Find("Head"); armL=transform.Find("Arm_L"); armR=transform.Find("Arm_R");
            leg0=transform.Find("Leg_0"); leg1=transform.Find("Leg_1");
            leg2=transform.Find("Leg_2"); leg3=transform.Find("Leg_3");
            tail=transform.Find("Tail_Rig");
            phase=Random.Range(0f,Mathf.PI*2f);
            summonStartScale=transform.localScale;
            transform.localScale=summonStartScale*.02f;
            summon=1f; summoned=true;
        }

        public void TriggerAttack(){ attack=1f; }
        public void TriggerHit(){ hit=1f; }
        public void TriggerCast(){ cast=1f; }
        public void TriggerSummon(){ summon=1f; summoned=true; }

        private void Update()
        {
            float t=Time.time*2.15f+phase;
            float walk=Mathf.Clamp01(attack*1.8f+cast*.4f);
            float gait=Mathf.Sin(t)*(.10f+walk*.90f);
            if(head!=null) head.localRotation=Quaternion.Euler(Mathf.Sin(t*.48f)*2.5f,Mathf.Sin(t*.35f)*4f,Mathf.Sin(t*.7f)*1.5f);
            Rotate(armL,new Vector3(-gait*38f,0,-8f));
            Rotate(armR,new Vector3(gait*38f,0,8f));
            Rotate(leg0,new Vector3(gait*32f,0,0)); Rotate(leg3,new Vector3(gait*32f,0,0));
            Rotate(leg1,new Vector3(-gait*32f,0,0)); Rotate(leg2,new Vector3(-gait*32f,0,0));
            if(tail!=null) tail.localRotation=Quaternion.Euler(Mathf.Sin(t*.7f)*8f,Mathf.Sin(t*.5f)*9f,Mathf.Sin(t)*5f);
            if(attack>0f) attack=Mathf.MoveTowards(attack,0f,Time.deltaTime*2.8f);
            if(hit>0f)
            {
                hit=Mathf.MoveTowards(hit,0f,Time.deltaTime*5f);
                transform.localRotation=baseRotation*Quaternion.Euler(0,0,Mathf.Sin(Time.time*85f)*hit*9f);
            }
            else transform.localRotation=Quaternion.Slerp(transform.localRotation,baseRotation,Time.deltaTime*8f);
            if(cast>0f) cast=Mathf.MoveTowards(cast,0f,Time.deltaTime*1.7f);
            if(summoned)
            {
                summon=Mathf.MoveTowards(summon,0f,Time.deltaTime*2.2f);
                float p=1f-summon;
                float eased=1f-Mathf.Pow(1f-p,3f);
                transform.localScale=Vector3.Lerp(Vector3.one*.02f,summonStartScale,eased);
                if(summon<=0f){summoned=false;transform.localScale=summonStartScale;}
            }
            else if(transform.localScale==Vector3.zero) transform.localScale=summonStartScale;
        }

        private static void Rotate(Transform target,Vector3 euler)
        { if(target!=null) target.localRotation=Quaternion.Euler(euler); }
    }
}