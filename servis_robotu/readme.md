SERVİS ROBOTU

PROJE AMACI

Robotun bir kitabevi ortamında belirlenen görev noktalarına otonom olarak gitmesi ve her noktada QR doğrulama yapması amaçlanmıştır.

GÖREV NOKTALARI


    INFORMATION_DESK
    SCIENCE_SECTION
    NOVEL_SECTION
    CHECKOUT_AREA


ÇALIŞTIRMA ADIMLARI

1.Simülasyonu ve Haritayı Başlatma:

Gazebo için:
source ~/nisa_ws/devel/setup.bash
roslaunch servis_robotu kitabevi_sim.launch

RViz için:
roslaunch turtlebot3_navigation turtlebot3_navigation.launch map_file:=$HOME/nisa_ws/src/servis_robotu/maps/kitabevi_haritasi.yaml

Not: Bu noktada RViz açıldığında "2D Pose Estimate" ile robotun haritadaki yerini doğrulamayı unutmayın.

2.Görev Yöneticisini Başlatma (Otonom Rota):

source ~/nisa_ws/devel/setup.bash
rosrun servis_robotu task_manager.py
