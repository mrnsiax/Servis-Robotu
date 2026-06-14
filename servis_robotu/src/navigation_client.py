#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rospy
import actionlib
import yaml
import os
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
from pyzbar import pyzbar
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
from rospkg import RosPack

class ServiceRobot:
    def __init__(self):
        rospy.init_node('servis_robotu_task_manager')
        
        self.bridge = CvBridge()
        self.current_qr_data = None
        self.report = {}
        
        # Kamera abonesi (Arka planda çalışır, pencere açmaz)
        self.image_sub = rospy.Subscriber("/camera/rgb/image_raw", Image, self.image_callback)
        
        self.client = actionlib.SimpleActionClient('move_base', MoveBaseAction)
        rospy.loginfo("move_base sunucusuna bağlanılıyor...")
        self.client.wait_for_server()
        rospy.loginfo("move_base sunucusuna bağlanıldı.")

    def image_callback(self, data):
        try:
            # Görüntüyü sadece işlemek için dönüştürüyoruz
            cv_image = self.bridge.imgmsg_to_cv2(data, "bgr8")
        except CvBridgeError:
            return

        # Arka planda QR kod çözme işlemi
        barcodes = pyzbar.decode(cv_image)
        for barcode in barcodes:
            self.current_qr_data = barcode.data.decode("utf-8")

    def verify_qr_with_retry(self, expected_qr):
        for deneme in range(1, 4):
            rospy.loginfo(f"QR Okuma Denemesi {deneme}/3... (Beklenen: {expected_qr})")
            self.current_qr_data = None
            
            start_time = rospy.Time.now().to_sec()
            while rospy.Time.now().to_sec() - start_time < 5.0:
                if self.current_qr_data is not None:
                    if self.current_qr_data == expected_qr:
                        rospy.loginfo("✓ Görev noktası doğrulandı! Bir sonraki hedefe geçiliyor.")
                        return "DOGRULANDI"
                    else:
                        rospy.logwarn(f"X Yanlış QR Kod okundu: {self.current_qr_data}")
                rospy.sleep(0.2)
            
            rospy.logwarn(f"Deneme {deneme} başarısız: QR kod algılanamadı.")
        
        rospy.logerr("X 3 denemede de QR kod okunamadı! Durum: ATLANDI (SKIPPED)")
        return "SKIPPED"

    def move_to_waypoint(self, name, coords):
        rospy.loginfo(f"\nHedefe gidiliyor: {name}")
        goal = MoveBaseGoal()
        goal.target_pose.header.frame_id = "map"
        goal.target_pose.header.stamp = rospy.Time.now()
        
        goal.target_pose.pose.position.x = coords['position']['x']
        goal.target_pose.pose.position.y = coords['position']['y']
        goal.target_pose.pose.orientation.z = coords['orientation']['z']
        goal.target_pose.pose.orientation.w = coords['orientation']['w']
        
        self.client.send_goal(goal)
        
        reached = self.client.wait_for_result(rospy.Duration(90.0))
        
        if reached and self.client.get_state() == actionlib.GoalStatus.SUCCEEDED:
            rospy.loginfo(f"Başarıyla ulaşıldı: {name}")
            return True
        else:
            self.client.cancel_goal()
            rospy.logerr(f"X {name} konumuna 90 saniyede ulaşılamadı! Durum: FAIL")
            return False

    def start_task(self):
        rp = RosPack()
        yaml_path = os.path.join(rp.get_path('servis_robotu'), 'launch', 'goals.yaml')
        
        with open(yaml_path, 'r') as f:
            config = yaml.safe_load(f)
        waypoints = config['waypoints']
        
        gorevler = [
            {"isim": "INFORMATION_DESK", "qr": "LOCATION=INFORMATION_DESK"},
            {"isim": "SCIENCE_SECTION", "qr": "LOCATION=SCIENCE_SECTION"},
            {"isim": "NOVEL_SECTION", "qr": "LOCATION=NOVEL_SECTION"},
            {"isim": "CHECKOUT_AREA", "qr": "LOCATION=CHECKOUT_AREA"}
        ]
        
        for gorev in gorevler:
            nokta = gorev["isim"]
            hedef_qr = gorev["qr"]
            
            if nokta in waypoints:
                if self.move_to_waypoint(nokta, waypoints[nokta]):
                    qr_durum = self.verify_qr_with_retry(hedef_qr)
                    self.report[nokta] = qr_durum
                else:
                    self.report[nokta] = "FAIL"
                rospy.sleep(1.0)
            else:
                self.report[nokta] = "EKSIK_KOORDINAT"
                
        rospy.loginfo("\n====== GÖREV SONU BAŞARIM RAPORU ======")
        for nokta, durum in self.report.items():
            rospy.loginfo(f"Nokta: {nokta:20} -> Durum: {durum}")
        rospy.loginfo("=======================================")

if __name__ == '__main__':
    try:
        robot = ServiceRobot()
        robot.start_task()
    except rospy.ROSInterruptException:
        pass
