#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rospy
import actionlib
import yaml
import os
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
from tf.transformations import quaternion_from_euler
from rospkg import RosPack

class TaskManager:
    def __init__(self):
        rospy.init_node('task_manager_node')
        self.report = {}
        
        self.client = actionlib.SimpleActionClient('move_base', MoveBaseAction)
        rospy.loginfo("move_base sunucusuna bağlanılıyor...")
        self.client.wait_for_server()
        rospy.loginfo("move_base sunucusuna bağlanıldı. Görev akışı başlıyor...")

    def move_to_location(self, name, target):
        rospy.loginfo(f"\n[GO_TO_LOCATION] Hedef: {name}")
        
        goal = MoveBaseGoal()
        goal.target_pose.header.frame_id = "map"
        goal.target_pose.header.stamp = rospy.Time.now()
        
        goal.target_pose.pose.position.x = target['goal']['x']
        goal.target_pose.pose.position.y = target['goal']['y']
        
        q = quaternion_from_euler(0, 0, target['goal']['yaw'])
        goal.target_pose.pose.orientation.x = q[0]
        goal.target_pose.pose.orientation.y = q[1]
        goal.target_pose.pose.orientation.z = q[2]
        goal.target_pose.pose.orientation.w = q[3]
        
        self.client.send_goal(goal)
        self.client.wait_for_result()
        
        if self.client.get_state() == actionlib.GoalStatus.SUCCEEDED:
            rospy.loginfo(f"✓ Robot {name} görev noktasına ulaştı. QR tarama modu aktif.")
            return True
        else:
            rospy.logerr(f"X {name} noktasına ulaşılamadı (Navigasyon hatası)!")
            return False

    def verify_qr_at_location(self, expected_qr):
        rospy.loginfo("[QR_VERIFY] Kameradan QR kod bekleniyor... (Maksimum kalma süresi: 90 saniye)")
        
        start_time = rospy.Time.now().to_sec()
        
        # Dökümandaki kural: İlk okuma başarısız olursa en az 2 yeniden deneme yapılır (Toplam 3 hak)
        for deneme in range(1, 4):
            if rospy.Time.now().to_sec() - start_time >= 90.0:
                break
                
            rospy.loginfo(f"Tarama denemesi {deneme}/3...")
            
            # Her bir deneme periyodunda 5 saniye boyunca kamerayı izle
            ic_start = rospy.Time.now().to_sec()
            while rospy.Time.now().to_sec() - ic_start < 5.0:
                if rospy.Time.now().to_sec() - start_time >= 90.0:
                    break
                    
                if rospy.has_param('/current_scanned_qr'):
                    scanned = rospy.get_param('/current_scanned_qr')
                    if scanned == expected_qr:
                        rospy.loginfo("✓ Görev noktası başarıyla doğrulandı!")
                        return "SUCCESS"
                    else:
                        rospy.logwarn(f"Farklı QR algılandı: {scanned}")
                rospy.sleep(0.2)
            
            rospy.logwarn(f"Deneme {deneme} başarısız (Doğru kod okunamadı).")
            if deneme < 3:
                rospy.sleep(1.0)
            
        rospy.logerr("X Maksimum deneme sınırına ulaşıldı veya 90 saniye doldu! Görev ATLANDI.")
        return "SKIPPED"

    def run(self):
        rp = RosPack()
        yaml_path = os.path.join(rp.get_path('servis_robotu'), 'config', 'mission.yaml')
        
        with open(yaml_path, 'r') as f:
            config = yaml.safe_load(f)
            
        locations = config['locations']
        
        for loc in locations:
            target_info = config[loc]
            
            nav_success = self.move_to_location(loc, target_info)
            
            if nav_success:
                status = self.verify_qr_at_location(target_info['qr_expected'])
                self.report[loc] = status
            else:
                self.report[loc] = "FAIL"
                
            rospy.sleep(1.0)
            
        rospy.loginfo("\n" + "="*40)
        rospy.loginfo("      GÖREV SONU BAŞARIM RAPORU      ")
        rospy.loginfo("="*40)
        for loc, status in self.report.items():
            rospy.loginfo(f"Nokta: {loc:20} -> Durum: {status}")
        rospy.loginfo("="*40)

if __name__ == '__main__':
    try:
        manager = TaskManager()
        manager.run()
    except rospy.ROSInterruptException:
        pass
