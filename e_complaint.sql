-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Feb 24, 2026 at 07:34 PM
-- Server version: 10.4.32-MariaDB
-- PHP Version: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `e_complaint`
--

-- --------------------------------------------------------

--
-- Table structure for table `complaints`
--

CREATE TABLE `complaints` (
  `id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
  `title` varchar(255) NOT NULL,
  `description` text NOT NULL,
  `location` varchar(100) DEFAULT NULL,
  `image` varchar(255) DEFAULT NULL,
  `assigned_worker_id` int(11) DEFAULT NULL,
  `status` enum('pending','in_progress','resolved') DEFAULT 'pending',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `resolved_image` varchar(255) DEFAULT NULL,
  `verification_status` enum('pending','verified') DEFAULT 'pending',
  `admin_verification` enum('pending','genuine','fake') DEFAULT 'pending'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `complaints`
--

INSERT INTO `complaints` (`id`, `user_id`, `title`, `description`, `location`, `image`, `assigned_worker_id`, `status`, `created_at`, `resolved_image`, `verification_status`, `admin_verification`) VALUES
(1, 1, 'street light', 'street', 'kavundampalayam', '100-certain-autism-diagnosis-givefastlink_Trim1_mp4-4_jpg.rf.10ba1161a7266f1934f16fccfbb1e97d.jpg', 2, 'resolved', '2026-02-19 18:39:50', 'Checked_2_mp4-34_jpg.rf.cc297dc9321bbe306923550bd5bae9c5.jpg', 'verified', 'genuine'),
(2, 1, 'water leak', 'abcd', 'saibaba colony', 'Checked_9_mov-124_jpg.rf.9ab7c2828d1ba9ca6438e79fc647d3c8.jpg', 2, 'resolved', '2026-02-19 19:37:06', 'Checked_9_mov-128_jpg.rf.e5101d60304cf1df4e7ea29ac2fbb7ad.jpg', 'pending', 'genuine'),
(3, 1, 'road damage', 'road damaged', 'Atlanta', 'Checked_46_mp4-56_jpg.rf.599f11c26ba9c0f67f3e4af9fa8b73a3.jpg', 2, 'in_progress', '2026-02-21 05:47:07', NULL, 'pending', 'pending');

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `id` int(11) NOT NULL,
  `username` varchar(50) NOT NULL,
  `email` varchar(100) NOT NULL,
  `password` varchar(255) NOT NULL,
  `role` enum('user','worker') DEFAULT 'user',
  `points` int(11) DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`id`, `username`, `email`, `password`, `role`, `points`) VALUES
(1, 'darwin', 'darwinkumar18emglitz@gmail.com', 'scrypt:32768:8:1$p4y6lIaBNT6H4VCM$92eeb199f8d94a06cd39dbb74224a35cbb880ee223982a48e0b61dc4125d7c96342f9342fe82bfa061d9bbfa052e18ed14c3828eaed7dd6cb2a9f133fd617c07', 'user', 20);

-- --------------------------------------------------------

--
-- Table structure for table `workers`
--

CREATE TABLE `workers` (
  `id` int(11) NOT NULL,
  `name` varchar(50) NOT NULL,
  `password` varchar(255) NOT NULL,
  `location` varchar(100) NOT NULL,
  `status` enum('free','busy') DEFAULT 'free',
  `role` enum('worker') DEFAULT 'worker',
  `email` varchar(200) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `workers`
--

INSERT INTO `workers` (`id`, `name`, `password`, `location`, `status`, `role`, `email`) VALUES
(1, 'Darwinkumar', 'scrypt:32768:8:1$MJFKWVTKpOtwxuh9$f04353c7deded4d053270c592204d6a11e75f7696ff9671e4a0374144ad7b352096caed3382b3ab3681276d1cd51cc1898a02f0da95abc02045da0888c92f512', 'kavundampalayam', 'busy', 'worker', 'darwin@gmail.com'),
(2, 'worker1', 'scrypt:32768:8:1$wZJfjMNceqhSv6S4$bff5ab126c9d80c3e3b931a492c8bb48663d7bb3f03d4ab21fc31380396f81943c5a12a2074a7cc1748a0665cb46d6386d4ef9342ba1a7d1e16cde1c60adf45e', 'saibaba colony', 'busy', 'worker', 'worker1@gmail.com');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `complaints`
--
ALTER TABLE `complaints`
  ADD PRIMARY KEY (`id`),
  ADD KEY `user_id` (`user_id`),
  ADD KEY `assigned_worker_id` (`assigned_worker_id`);

--
-- Indexes for table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `email` (`email`);

--
-- Indexes for table `workers`
--
ALTER TABLE `workers`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `email` (`email`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `complaints`
--
ALTER TABLE `complaints`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- AUTO_INCREMENT for table `users`
--
ALTER TABLE `users`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `workers`
--
ALTER TABLE `workers`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `complaints`
--
ALTER TABLE `complaints`
  ADD CONSTRAINT `complaints_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`),
  ADD CONSTRAINT `complaints_ibfk_2` FOREIGN KEY (`assigned_worker_id`) REFERENCES `workers` (`id`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
