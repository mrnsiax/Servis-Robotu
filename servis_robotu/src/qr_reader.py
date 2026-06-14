#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rospy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
from pyzbar import pyzbar

class QRReader:
    def __init__(self):
        rospy.init_node('qr_reader_node')
        self.bridge = CvBridge()
        # Pencere açmadan arka planda kamerayı dinler
        self.image_sub = rospy.Subscriber("/camera/rgb/image_raw", Image, self.image_callback)
        rospy.loginfo("QR Reader Düğümü Başlatıldı...")

    def image_callback(self, data):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(data, "bgr8")
        except CvBridgeError:
            return

        barcodes = pyzbar.decode(cv_image)
        if barcodes:
            for barcode in barcodes:
                qr_text = barcode.data.decode("utf-8")
                # Okunan kodu tüm ROS sisteminin erişebileceği ortak parametreye yaz
                rospy.set_param('/current_scanned_qr', qr_text)
        else:
            # Kod görünmüyorsa parametreyi temizle
            if rospy.has_param('/current_scanned_qr'):
                rospy.delete_param('/current_scanned_qr')

if __name__ == '__main__':
    try:
        node = QRReader()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
