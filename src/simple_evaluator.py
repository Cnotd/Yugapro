"""
简化版评估器
直接基于角度数据和稳定性进行评估,不依赖大模型
"""

from typing import Dict, List


class SimpleEvaluator:
    """简化版评估器"""

    @staticmethod
    def _normalize_pose_standards(pose_standards: Dict) -> Dict:
        # 外部传入 None 或错误类型时统一转为空规则，避免后续 in 操作崩溃。
        return pose_standards if isinstance(pose_standards, dict) else {}

    def evaluate(
        self,
        stats: Dict,
        stability_score: float,
        pose_name: str,
        pose_standards: Dict,
    ) -> Dict:
        """
        基于数据和规则进行评估

        Args:
            stats: 统计特征
            stability_score: 稳定性评分
            pose_name: 动作名称
            pose_standards: 动作标准库

        Returns:
            评估结果字典
        """
        # 1. 计算角度准确性 (40分)
        pose_standards = self._normalize_pose_standards(pose_standards)
        accuracy_score = self._calculate_accuracy(stats, pose_standards)

        # 2. 计算动作稳定性 (30分)
        stability_scaled_score = min(30, int(stability_score * 3))

        # 3. 计算整体协调性 (30分)
        coordination_score = self._calculate_coordination(stats, stability_score)

        # 总分
        total_score = accuracy_score + stability_scaled_score + coordination_score

        # 4. 识别主要问题
        problems = self._identify_problems(stats, pose_standards)

        # 5. 提供改进建议
        suggestions = self._generate_suggestions(problems, pose_standards)

        return {
            "success": True,
            "data": {
                "score": {
                    "total": total_score,
                    "accuracy": accuracy_score,
                    "stability": stability_scaled_score,
                    "coordination": coordination_score,
                },
                "problems": problems,
                "suggestions": suggestions,
            },
        }

    def _angle_mapping(self, means, targets) -> Dict[str, List[str]]:
        """把 MediaPipe 角度字段映射到规则库里的中文角度名。"""
        mapping = {
            "left_knee": ["膝关节", "支撑腿膝关节", "前腿膝关节", "后腿膝关节"],
            "right_knee": ["膝关节", "支撑腿膝关节", "前腿膝关节", "后腿膝关节"],
            "left_hip": ["髋关节", "抬髋关节"],
            "right_hip": ["髋关节", "抬髋关节"],
            "spine_angle": ["脊柱角度", "脊柱延展"],
            "body_tilt": ["侧屈角度"],
            "left_shoulder": ["肩关节", "手臂伸展"],
            "right_shoulder": ["肩关节", "手臂伸展"],
        }

        # Infer roles independently of camera mirroring for bent-leg poses.
        if "left_knee" in means and "right_knee" in means:
            bent, straight = sorted(("left", "right"), key=lambda s: means[s + "_knee"])
            if "前腿膝关节" in targets:
                mapping[bent + "_knee"] = ["前腿膝关节"]
                mapping[straight + "_knee"] = ["后腿膝关节"]
            if "支撑腿膝关节" in targets:
                mapping[bent + "_knee"] = []
                if "抬髋关节" in targets:
                    mapping[straight + "_hip"] = []
        return mapping

    def _calculate_accuracy(self, stats: Dict, pose_standards: Dict) -> int:
        """计算角度准确性评分 (0-40分)"""
        pose_standards = self._normalize_pose_standards(pose_standards)
        if "mean" not in stats or not pose_standards or "angles" not in pose_standards:
            return 20  # 默认中等分数

        mean_angles = stats["mean"]
        standard_angles = pose_standards["angles"]
        angle_mapping = self._angle_mapping(mean_angles, standard_angles)

        # 计算符合标准的角度数量
        compliant_count = 0
        total_checks = 0

        for measured_name, measured_value in mean_angles.items():
            for standard_name, angle_range in standard_angles.items():
                if standard_name in angle_mapping.get(measured_name, []):
                    total_checks += 1
                    min_val, max_val = angle_range
                    if min_val <= measured_value <= max_val:
                        compliant_count += 1
                    break

        if total_checks == 0:
            raise ValueError("No measurable angles match this pose")

        # 符合标准的角度占比越高，准确性得分越高。
        accuracy_ratio = compliant_count / total_checks
        return int(accuracy_ratio * 40)

    def _calculate_coordination(self, stats: Dict, stability_score: float) -> int:
        """计算整体协调性评分 (0-30分)"""
        # 基于角度标准差来评估协调性
        if not stats.get("std"):
            return 15  # 默认中等分数

        std_angles = stats["std"]
        avg_std = sum(std_angles.values()) / len(std_angles)

        # 标准差越小,动作越协调
        if avg_std < 2:
            return 28
        if avg_std < 4:
            return 25
        if avg_std < 6:
            return 20
        return 15

    def _identify_problems(self, stats: Dict, pose_standards: Dict) -> List[str]:
        """识别主要问题"""
        pose_standards = self._normalize_pose_standards(pose_standards)
        problems = []

        if "mean" not in stats or not pose_standards or "angles" not in pose_standards:
            return ["需要更多信息来分析问题"]

        mean_angles = stats["mean"]
        standard_angles = pose_standards["angles"]
        angle_mapping = self._angle_mapping(mean_angles, standard_angles)

        # 检查角度是否符合标准
        for measured_name, measured_value in mean_angles.items():
            for standard_name, angle_range in standard_angles.items():
                if standard_name in angle_mapping.get(measured_name, []):
                    min_val, max_val = angle_range
                    if measured_value < min_val:
                        problems.append(
                            f"{standard_name}角度过小({measured_value:.1f}°,标准范围{min_val}-{max_val}°)"
                        )
                    elif measured_value > max_val:
                        problems.append(
                            f"{standard_name}角度过大({measured_value:.1f}°,标准范围{min_val}-{max_val}°)"
                        )
                    break

        # Only report deviations observed in this sample.
        return list(dict.fromkeys(problems))[:3]

    def _generate_suggestions(self, problems: List[str], pose_standards: Dict) -> List[str]:
        """生成改进建议"""
        pose_standards = self._normalize_pose_standards(pose_standards)
        suggestions = []

        if "common_errors" in pose_standards:
            # 根据问题关键词生成用户能理解的训练建议。
            for problem in problems[:3]:
                if "膝关节" in problem or "腿" in problem:
                    suggestions.append("注意膝盖对齐,保持支撑腿稳定发力")
                elif "髋关节" in problem or "髋部" in problem:
                    suggestions.append("调整髋部位置,保持骨盆展开且不要下沉")
                elif "脊柱" in problem:
                    suggestions.append("保持脊柱延展,避免拱背或塌腰")
                elif "肩关节" in problem or "手臂" in problem:
                    suggestions.append("展开肩膀并主动延伸手臂,保持上下肢对齐")
                elif "角度" in problem:
                    suggestions.append("微调角度,逐渐达到标准范围")

        return list(dict.fromkeys(suggestions))[:3]
