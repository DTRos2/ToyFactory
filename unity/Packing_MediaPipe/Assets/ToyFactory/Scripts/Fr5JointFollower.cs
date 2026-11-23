using System.Collections.Generic;
using RosMessageTypes.Sensor;
using Unity.Robotics.ROSTCPConnector;
using Unity.Robotics.UrdfImporter;
using UnityEngine;

namespace ToyFactory.Robot
{
    public class Fr5JointFollower : MonoBehaviour
    {
        [SerializeField] string m_JointStateTopic = "/fr5/joint_states";

        readonly Dictionary<string, ArticulationBody> m_Joints = new();
        ROSConnection m_Ros;
        string m_SubscribedTopic;
        bool m_ReceivedPose;

        void Start()
        {
            foreach (var joint in GetComponentsInChildren<UrdfJointRevolute>())
            {
                if (joint.TryGetComponent(out ArticulationBody body))
                    m_Joints.Add(joint.jointName, body);
            }

            if (m_Joints.Count == 0)
            {
                Debug.LogError("[ToyFactory] FR5 has no imported revolute joints.", this);
                return;
            }

            m_Ros = ROSConnection.GetOrCreateInstance();
            m_SubscribedTopic = m_JointStateTopic;
            m_Ros.Subscribe<JointStateMsg>(m_SubscribedTopic, OnJointState);
            Debug.Log($"[ToyFactory] FR5: waiting for {m_SubscribedTopic}.", this);
        }

        void OnDestroy()
        {
            if (m_Ros != null && m_SubscribedTopic != null)
                m_Ros.Unsubscribe(m_SubscribedTopic);
        }

        void OnJointState(JointStateMsg message)
        {
            if (!isActiveAndEnabled || message.name.Length != message.position.Length) return;

            for (int i = 0; i < message.name.Length; i++)
            {
                float angleDeg = (float)message.position[i] * Mathf.Rad2Deg;
                if (!float.IsFinite(angleDeg)
                    || !m_Joints.TryGetValue(message.name[i], out ArticulationBody body)
                    || body == null) continue;

                var drive = body.xDrive;
                drive.target = angleDeg;
                body.xDrive = drive;
                if (!m_ReceivedPose)
                {
                    m_ReceivedPose = true;
                    Debug.Log($"[ToyFactory] FR5: first joint state received on {m_SubscribedTopic}.", this);
                }
            }
        }
    }
}
