import java.util.Arrays;
import java.util.HashMap;
import java.util.Map;

public class TwoSum {
    // One pass: remember every value we have seen and where.
    static int[] twoSum(int[] nums, int target) {
        Map<Integer, Integer> seen = new HashMap<>();
        for (int i = 0; i < nums.length; i++) {
            int need = target - nums[i];
            if (seen.containsKey(need)) {
                return new int[] { seen.get(need), i };
            }
            seen.put(nums[i], i);
        }
        return new int[0];
    }

    public static void main(String[] args) {
        int[] nums = { 2, 7, 11, 15 };
        System.out.println("nums   = " + Arrays.toString(nums));
        System.out.println("target = 9");
        System.out.println("answer = " + Arrays.toString(twoSum(nums, 9)));
        System.out.println("check  = " + Arrays.toString(twoSum(new int[] { 3, 2, 4 }, 6)));
    }
}
