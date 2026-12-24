"""Optional offline MediaPipe 0.10.x Solutions worker. No model downloads."""
import sys,json
from pathlib import Path
from contextlib import ExitStack
import cv2 as cv
import mediapipe as mp


def points(xs,ids):
    return [[round(xs[i].x,5),round(xs[i].y,5)] for i in ids]


def run(d):
    src=json.loads((d/'inputs.json').read_text())['plate']
    total=json.loads((d/"meta.json").read_text())[0]["frames"]
    models=Path(mp.__file__).resolve().parent/'modules'
    for path in ('pose_landmark/pose_landmark_full','hand_landmark/hand_landmark_full','face_landmark/face_landmark'):
        if not (models/(path+'.tflite')).is_file():raise ValueError('Missing bundled '+path)
    cv.setNumThreads(1)
    cap=cv.VideoCapture(src,cv.CAP_FFMPEG)
    with ExitStack() as stack:
        pose=stack.enter_context(mp.solutions.pose.Pose(static_image_mode=True,model_complexity=1,min_detection_confidence=.45))
        face=stack.enter_context(mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=4,min_detection_confidence=.42))
        hands=stack.enter_context(mp.solutions.hands.Hands(static_image_mode=True,max_num_hands=4,min_detection_confidence=.4))
        out=stack.enter_context((d/'landmarks.jsonl').open('x'))
        i=0
        while True:
            ok,im=cap.read()
            if not ok:break
            rgb=cv.cvtColor(cv.resize(im,(768,432),interpolation=cv.INTER_AREA),cv.COLOR_BGR2RGB)
            subjects=[]
            for m in face.process(rgb).multi_face_landmarks or []:
                x=m.landmark
                subjects.append(dict(face=points(x,[10,152,234,454,127,356,1,50,280,67,297,93,323,172,397]),
                                     eyes=points(x,[33,133,159,145,362,263,386,374,70,300]),
                                     lips=points(x,[61,291,0,17,13,14,78,308])))
            palms=[points(m.landmark,range(21)) for m in hands.process(rgb).multi_hand_landmarks or []]
            body=pose.process(rgb).pose_landmarks
            joints={j:points(body.landmark,[j])[0] for j in range(11,33) if body.landmark[j].visibility>.6} if body else {}
            print(json.dumps(dict(frame=i,faces=subjects,hands=palms,body=joints)),file=out,flush=True)
            i+=1
            if i%20==0:
                path=d/'progress-landmarks.tmp'
                path.write_text(json.dumps(dict(phase='Finding face, hand and body landmarks',frame=i,total=total,clearance=False)))
                path.replace(d/'progress.json')
    cap.release()


if __name__=='__main__':run(Path(sys.argv[1]))
